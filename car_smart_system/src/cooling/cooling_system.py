#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
نظام التبريد الذكي للرازبيري باي
"""

import RPi.GPIO as GPIO
import logging
import time
import json
import subprocess
from datetime import datetime
from pathlib import Path

class CoolingSystem:
    """نظام التحكم في التبريد"""
    
    def __init__(self, fan_pin=18, temp_sensor_pin=4, temp_threshold=55):
        self.logger = logging.getLogger("Cooling")
        self.FAN_PIN = fan_pin
        self.TEMP_SENSOR_PIN = temp_sensor_pin
        self.TEMP_THRESHOLD = temp_threshold
        self.running = False
        
        # إعدادات التبريد
        self.cooling_config = {
            'hysteresis': 5,
            'pwm_frequency': 25000,
            'max_fan_speed': 100,
            'min_fan_speed': 0,
            'temp_check_interval': 5,
            'log_interval': 60,
            'last_log_time': 0
        }
        
        # بيانات التبريد
        self.cooling_data = {
            'cpu_temp': 0.0,
            'gpu_temp': 0.0,
            'ambient_temp': 0.0,
            'fan_speed': 0,
            'fan_running': False,
            'auto_mode': True,
            'last_update': datetime.now()
        }
        
        # إعداد GPIO
        self.setup_gpio()
        
        # إعداد PWM للمروحة
        self.setup_pwm()
        
        # تحميل الإعدادات
        self.load_config()
    
    def setup_gpio(self):
        """إعداد دبابيس GPIO"""
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.FAN_PIN, GPIO.OUT)
            GPIO.output(self.FAN_PIN, GPIO.LOW)
            
            self.logger.info(f"✅ GPIO التبريد جاهز | Fan Pin: {self.FAN_PIN}")
            
        except Exception as e:
            self.logger.error(f"❌ فشل إعداد GPIO: {e}")
            raise
    
    def setup_pwm(self):
        """إعداد PWM للمروحة"""
        try:
            self.pwm = GPIO.PWM(self.FAN_PIN, self.cooling_config['pwm_frequency'])
            self.pwm.start(0)  # بدء بإيقاف المروحة
            self.logger.info(f"✅ PWM جاهز | تردد: {self.cooling_config['pwm_frequency']}Hz")
            
        except Exception as e:
            self.logger.error(f"❌ فشل إعداد PWM: {e}")
            self.pwm = None
    
    def load_config(self):
        """تحميل إعدادات التبريد"""
        try:
            config_file = Path('config/cooling_config.json')
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.cooling_config.update(config)
        except Exception as e:
            self.logger.warning(f"⚠️  لا يمكن تحميل إعدادات التبريد: {e}")
    
    def read_cpu_temperature(self):
        """قراءة درجة حرارة المعالج"""
        try:
            result = subprocess.run(
                ['vcgencmd', 'measure_temp'],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                temp_str = result.stdout.strip()
                temp_value = float(temp_str.split('=')[1].split("'")[0])
                self.cooling_data['cpu_temp'] = temp_value
                return temp_value
            else:
                return 0.0
                
        except Exception as e:
            self.logger.error(f"خطأ في قراءة حرارة المعالج: {e}")
            return 0.0
    
    def read_ambient_temperature(self):
        """قراءة درجة حرارة المحيط (DHT22)"""
        try:
            # محاكاة - يمكن استبدالها بقراءة حقيقية من DHT22
            import random
            temp = 25 + random.uniform(-5, 10)
            self.cooling_data['ambient_temp'] = round(temp, 1)
            return temp
            
        except Exception as e:
            self.logger.error(f"خطأ في قراءة حرارة المحيط: {e}")
            return 25.0
    
    def calculate_fan_speed(self, cpu_temp):
        """حساب سرعة المروحة بناءً على الحرارة"""
        if not self.cooling_data['auto_mode']:
            # الوضع اليدوي
            return self.cooling_data['fan_speed']
        
        # حساب السرعة التلقائية
        if cpu_temp < self.TEMP_THRESHOLD:
            return 0  # إيقاف المروحة
        
        elif cpu_temp < 60:
            # سرعة بطيئة 40%
            return 40
        
        elif cpu_temp < 70:
            # سرعة متوسطة 70%
            return 70
        
        elif cpu_temp < 80:
            # سرعة عالية 90%
            return 90
        
        else:
            # سرعة قصوى 100%
            return 100
    
    def control_fan(self, target_speed):
        """التحكم في سرعة المروحة"""
        try:
            current_speed = self.cooling_data['fan_speed']
            
            # تغيير تدريجي للسرعة
            if target_speed != current_speed:
                step = 5 if target_speed > current_speed else -5
                new_speed = current_speed + step
                
                # التأكد من أن السرعة ضمن الحدود
                new_speed = max(self.cooling_config['min_fan_speed'],
                               min(self.cooling_config['max_fan_speed'], new_speed))
                
                # تطبيق السرعة الجديدة
                if self.pwm:
                    self.pwm.ChangeDutyCycle(new_speed)
                
                self.cooling_data['fan_speed'] = new_speed
                self.cooling_data['fan_running'] = new_speed > 0
                
                # تسجيل تغيير السرعة
                if abs(target_speed - current_speed) >= 10:
                    self.logger.info(f"🌡️  {self.cooling_data['cpu_temp']:.1f}°C | "
                                   f"مروحة: {current_speed}% → {new_speed}%")
                
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"خطأ في التحكم بالمروحة: {e}")
            return False
    
    def save_cooling_data(self):
        """حفظ بيانات التبريد"""
        try:
            log_file = Path(f"logs/cooling_log_{datetime.now().strftime('%Y%m%d')}.csv")
            
            # إنشاء الرأس إذا كان الملف جديداً
            if not log_file.exists():
                with open(log_file, 'w', encoding='utf-8') as f:
                    f.write('timestamp,cpu_temp,ambient_temp,fan_speed,fan_running\n')
            
            # إضافة البيانات
            with open(log_file, 'a', encoding='utf-8') as f:
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                f.write(f"{timestamp},{self.cooling_data['cpu_temp']:.1f},"
                       f"{self.cooling_data['ambient_temp']:.1f},"
                       f"{self.cooling_data['fan_speed']},"
                       f"{int(self.cooling_data['fan_running'])}\n")
                        
        except Exception as e:
            self.logger.error(f"خطأ في حفظ بيانات التبريد: {e}")
    
    def check_temperature_alerts(self):
        """فحص تنبيهات الحرارة"""
        cpu_temp = self.cooling_data['cpu_temp']
        
        if cpu_temp > 80:
            self.logger.critical(f"🚨 حرارة عالية جداً: {cpu_temp:.1f}°C")
            return "CRITICAL"
        elif cpu_temp > 70:
            self.logger.warning(f"⚠️  حرارة عالية: {cpu_temp:.1f}°C")
            return "WARNING"
        elif cpu_temp > self.TEMP_THRESHOLD + 10:
            self.logger.info(f"🔥 حرارة مرتفعة: {cpu_temp:.1f}°C")
            return "ELEVATED"
        
        return "NORMAL"
    
    def set_manual_speed(self, speed):
        """ضبط سرعة يدوية للمروحة"""
        try:
            speed = max(0, min(100, speed))
            self.cooling_data['auto_mode'] = False
            self.cooling_data['fan_speed'] = speed
            
            if self.pwm:
                self.pwm.ChangeDutyCycle(speed)
            
            self.cooling_data['fan_running'] = speed > 0
            self.logger.info(f"⚙️  ضبط يدوي للمروحة: {speed}%")
            
            return True
            
        except Exception as e:
            self.logger.error(f"خطأ في الضبط اليدوي: {e}")
            return False
    
    def set_auto_mode(self):
        """تفعيل الوضع التلقائي"""
        self.cooling_data['auto_mode'] = True
        self.logger.info("🔄 تفعيل الوضع التلقائي للتبريد")
    
    def start(self):
        """بدء نظام التبريد"""
        self.logger.info("❄️ بدء نظام التبريد الذكي...")
        self.running = True
        
        # قراءة الحرارة الأولية
        initial_temp = self.read_cpu_temperature()
        self.logger.info(f"🌡️  الحرارة الابتدائية: {initial_temp:.1f}°C")
        
        try:
            while self.running:
                # قراءة درجات الحرارة
                cpu_temp = self.read_cpu_temperature()
                ambient_temp = self.read_ambient_temperature()
                
                # حساب سرعة المروحة
                target_speed = self.calculate_fan_speed(cpu_temp)
                
                # التحكم في المروحة
                self.control_fan(target_speed)
                
                # فحص تنبيهات الحرارة
                alert_level = self.check_temperature_alerts()
                
                # تحديث وقت التحديث الأخير
                self.cooling_data['last_update'] = datetime.now()
                
                # تسجيل البيانات الدورية
                current_time = time.time()
                if current_time - self.cooling_config['last_log_time'] >= self.cooling_config['log_interval']:
                    self.save_cooling_data()
                    self.cooling_config['last_log_time'] = current_time
                
                # انتظار الفاصل الزمني
                time.sleep(self.cooling_config['temp_check_interval'])
                
        except KeyboardInterrupt:
            self.logger.info("إيقاف نظام التبريد")
        except Exception as e:
            self.logger.error(f"خطأ في نظام التبريد: {e}")
        finally:
            self.stop()
    
    def stop(self):
        """إيقاف نظام التبريد"""
        self.logger.info("إيقاف نظام التبريد")
        self.running = False
        
        # إيقاف المروحة
        if self.pwm:
            self.pwm.stop()
        
        GPIO.cleanup()
    
    @property
    def is_running(self):
        return self.running
    
    def get_cooling_status(self):
        """الحصول على حالة التبريد"""
        return {
            'cpu_temp': self.cooling_data['cpu_temp'],
            'ambient_temp': self.cooling_data['ambient_temp'],
            'fan_speed': self.cooling_data['fan_speed'],
            'fan_running': self.cooling_data['fan_running'],
            'auto_mode': self.cooling_data['auto_mode'],
            'last_update': self.cooling_data['last_update'].isoformat()
        }

if __name__ == "__main__":
    # اختبار النظام
    import logging
    
    logging.basicConfig(level=logging.INFO)
    
    print("❄️ اختبار نظام التبريد")
    print("توصيلات افتراضية:")
    print(f"  Fan Pin: 18")
    print(f"  Temp Threshold: 55°C")
    
    try:
        cooling = CoolingSystem()
        cooling.start()
    except KeyboardInterrupt:
        print("\nإيقاف الاختبار")