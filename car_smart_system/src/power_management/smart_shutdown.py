#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
نظام الإغلاق الذكي وإدارة الطاقة
"""

import RPi.GPIO as GPIO
import logging
import time
import subprocess
import json
from datetime import datetime
from pathlib import Path

class PowerManager:
    """إدارة طاقة النظام والبطارية"""
    
    def __init__(self, acc_pin=17, relay_pin=27, shutdown_delay=30):
        self.logger = logging.getLogger("PowerManager")
        self.ACC_PIN = acc_pin
        self.RELAY_PIN = relay_pin
        self.SHUTDOWN_DELAY = shutdown_delay
        self.running = False
        
        # إعدادات الطاقة
        self.power_config = {
            'min_voltage': 11.5,
            'max_voltage': 14.8,
            'check_interval': 60,
            'last_check': 0,
            'shutdown_countdown': 0
        }
        
        # بيانات الطاقة
        self.power_data = {
            'battery_voltage': 12.6,
            'acc_state': False,
            'system_status': 'RUNNING',
            'shutdown_pending': False,
            'last_update': datetime.now()
        }
        
        # إعداد GPIO
        self.setup_gpio()
        
        # تحميل الإعدادات
        self.load_config()
    
    def setup_gpio(self):
        """إعداد دبابيس GPIO"""
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.ACC_PIN, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
            GPIO.setup(self.RELAY_PIN, GPIO.OUT, initial=GPIO.HIGH)
            
            # إضافة مستشعر للـ ACC
            GPIO.add_event_detect(
                self.ACC_PIN,
                GPIO.BOTH,
                callback=self.acc_state_changed,
                bouncetime=200
            )
            
            self.logger.info(f"✅ GPIO جاهز | ACC: {self.ACC_PIN} | Relay: {self.RELAY_PIN}")
            
        except Exception as e:
            self.logger.error(f"❌ فشل إعداد GPIO: {e}")
            raise
    
    def load_config(self):
        """تحميل إعدادات الطاقة"""
        try:
            config_file = Path('config/power_config.json')
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.power_config.update(config)
        except Exception as e:
            self.logger.warning(f"⚠️  لا يمكن تحميل إعدادات الطاقة: {e}")
    
    def acc_state_changed(self, channel):
        """تغير حالة سلك ACC"""
        try:
            acc_state = GPIO.input(channel)
            self.power_data['acc_state'] = bool(acc_state)
            
            if acc_state == GPIO.HIGH:
                self.logger.info("🚗 السيارة مشغلة - ACC HIGH")
                self.power_data['system_status'] = 'RUNNING'
                self.power_data['shutdown_pending'] = False
                self.power_data['shutdown_countdown'] = 0
                
                # تشغيل الريلي إذا كان مطفأ
                GPIO.output(self.RELAY_PIN, GPIO.HIGH)
                
            else:
                self.logger.warning("🔌 السيارة مطفأة - ACC LOW")
                self.power_data['system_status'] = 'SHUTDOWN_PENDING'
                self.power_data['shutdown_pending'] = True
                self.power_data['shutdown_countdown'] = self.SHUTDOWN_DELAY
                
        except Exception as e:
            self.logger.error(f"خطأ في قراءة حالة ACC: {e}")
    
    def read_battery_voltage(self):
        """قراءة جهد البطارية (محاكاة/حقيقي)"""
        try:
            # محاكاة للاختبار - يمكن استبدالها بقراءة ADC حقيقي
            import random
            if self.power_data['acc_state']:
                # عندما تكون السيارة مشغلة
                voltage = 13.8 + random.uniform(-0.3, 0.3)
            else:
                # عندما تكون السيارة مطفأة
                voltage = 12.4 + random.uniform(-0.2, 0.2)
            
            self.power_data['battery_voltage'] = round(voltage, 2)
            
            # تحذير إذا كان الجهد منخفض
            if voltage < self.power_config['min_voltage']:
                self.logger.warning(f"⚠️  جهد البطارية منخفض: {voltage:.1f}V")
                
            return voltage
            
        except Exception as e:
            self.logger.error(f"خطأ في قراءة جهد البطارية: {e}")
            return 12.0
    
    def check_shutdown_conditions(self):
        """فحص شروط الإغلاق"""
        current_time = time.time()
        
        # فحص كل فترة
        if current_time - self.power_config['last_check'] >= self.power_config['check_interval']:
            voltage = self.read_battery_voltage()
            self.power_config['last_check'] = current_time
            
            # إذا كان الجهد منخفض جداً، إغلاق فوري
            if voltage < 11.0:
                self.logger.critical("🚨 جهد البطارية منخفض جداً - إغلاق فوري!")
                self.emergency_shutdown()
                return True
        
        # إذا كان الإغلاق معلقاً
        if self.power_data['shutdown_pending']:
            if self.power_data['shutdown_countdown'] > 0:
                self.power_data['shutdown_countdown'] -= 1
                
                # تنبيه كل 10 ثواني
                if self.power_data['shutdown_countdown'] % 10 == 0:
                    self.logger.warning(f"⏳ الإغلاق خلال {self.power_data['shutdown_countdown']} ثانية...")
                    
            else:
                # وقت الإغلاق
                self.logger.info("⏰ وقت الإغلاق - بدء العملية...")
                self.safe_shutdown()
                return True
        
        return False
    
    def safe_shutdown(self):
        """إغلاق النظام بأمان"""
        self.logger.info("🔌 بدء إغلاق النظام بأمان...")
        
        try:
            # 1. إخطار الأنظمة الأخرى
            self.notify_systems()
            
            # 2. حفظ جميع البيانات
            self.save_power_data()
            
            # 3. إغلاق الخدمات
            self.logger.info("💾 حفظ البيانات وإغلاق الخدمات...")
            subprocess.run(['sync'], check=True)
            
            # 4. إغلاق النظام
            self.logger.info("🔄 إغلاق النظام...")
            subprocess.run(['sudo', 'shutdown', '-h', 'now'], check=True)
            
            # 5. فصل الطاقة عبر الريلي
            time.sleep(5)
            GPIO.output(self.RELAY_PIN, GPIO.LOW)
            
        except Exception as e:
            self.logger.error(f"خطأ في الإغلاق: {e}")
            # فصل الطاقة فورياً في حالة الخطأ
            GPIO.output(self.RELAY_PIN, GPIO.LOW)
    
    def emergency_shutdown(self):
        """إغلاق طارئ"""
        self.logger.critical("🚨 إغلاق طارئ للنظام!")
        GPIO.output(self.RELAY_PIN, GPIO.LOW)
        time.sleep(1)
        subprocess.run(['sudo', 'halt'], check=True)
    
    def notify_systems(self):
        """إخطار الأنظمة الأخرى بالإغلاق"""
        # يمكن إضافة إشعارات للأنظمة الأخرى هنا
        self.logger.info("📢 إخطار الأنظمة بالإغلاق...")
    
    def save_power_data(self):
        """حفظ بيانات الطاقة"""
        try:
            log_file = Path(f"logs/power_log_{datetime.now().strftime('%Y%m%d')}.json")
            
            data = {
                'timestamp': datetime.now().isoformat(),
                'battery_voltage': self.power_data['battery_voltage'],
                'acc_state': self.power_data['acc_state'],
                'system_status': self.power_data['system_status'],
                'shutdown_reason': 'NORMAL' if self.power_data['shutdown_pending'] else 'EMERGENCY'
            }
            
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(data, ensure_ascii=False) + '\n')
                
        except Exception as e:
            self.logger.error(f"خطأ في حفظ بيانات الطاقة: {e}")
    
    def start(self):
        """بدء مراقبة الطاقة"""
        self.logger.info("⚡ بدء نظام إدارة الطاقة...")
        self.running = True
        
        # قراءة الحالة الأولية
        initial_state = GPIO.input(self.ACC_PIN)
        self.power_data['acc_state'] = bool(initial_state)
        
        if initial_state == GPIO.HIGH:
            self.logger.info("🚗 السيارة تعمل عند البدء")
        else:
            self.logger.warning("🔌 السيارة مطفأة - بدء العد التنازلي")
            self.power_data['shutdown_pending'] = True
            self.power_data['shutdown_countdown'] = self.SHUTDOWN_DELAY
        
        try:
            while self.running:
                # فحص شروط الإغلاق
                if self.check_shutdown_conditions():
                    break
                
                # تحديث البيانات
                self.power_data['last_update'] = datetime.now()
                
                # تسجيل البيانات كل دقيقة
                if int(time.time()) % 60 == 0:
                    self.save_power_data()
                
                time.sleep(1)  # التحقق كل ثانية
                
        except KeyboardInterrupt:
            self.logger.info("إيقاف نظام الطاقة")
        except Exception as e:
            self.logger.error(f"خطأ في نظام الطاقة: {e}")
        finally:
            self.stop()
    
    def stop(self):
        """إيقاف نظام الطاقة"""
        self.logger.info("إيقاف نظام إدارة الطاقة")
        self.running = False
        GPIO.cleanup()
    
    @property
    def is_running(self):
        return self.running
    
    def get_power_status(self):
        """الحصول على حالة الطاقة"""
        return {
            'battery_voltage': self.power_data['battery_voltage'],
            'acc_state': self.power_data['acc_state'],
            'system_status': self.power_data['system_status'],
            'shutdown_pending': self.power_data['shutdown_pending'],
            'shutdown_countdown': self.power_data['shutdown_countdown']
        }

if __name__ == "__main__":
    # اختبار النظام
    import logging
    
    logging.basicConfig(level=logging.INFO)
    
    print("🔋 اختبار نظام إدارة الطاقة")
    print("توصيلات افتراضية:")
    print(f"  ACC Pin: 17")
    print(f"  Relay Pin: 27")
    print(f"  Shutdown Delay: 30 seconds")
    
    try:
        manager = PowerManager()
        manager.start()
    except KeyboardInterrupt:
        print("\nإيقاف الاختبار")