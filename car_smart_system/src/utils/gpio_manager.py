#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مدير GPIO متقدم للرازبيري باي
"""

import RPi.GPIO as GPIO
import logging
import json
import time
from threading import Timer
from pathlib import Path

class GPIOManager:
    """إدارة متقدمة لدبابيس GPIO"""
    
    def __init__(self, config_file="config/pins_config.json"):
        self.logger = logging.getLogger("GPIO")
        self.config_file = config_file
        
        # إعداد GPIO
        self.setup_mode()
        
        # تحميل التكوين
        self.pins_config = self.load_config()
        
        # سجل الحالة
        self.pin_states = {}
        self.pin_callbacks = {}
        self.pwm_objects = {}
        
        self.logger.info("✅ مدير GPIO جاهز")
    
    def setup_mode(self):
        """إعداد وضع GPIO"""
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
        except Exception as e:
            self.logger.error(f"❌ فشل إعداد GPIO: {e}")
            raise
    
    def load_config(self):
        """تحميل تكوين الدبابيس"""
        try:
            config_path = Path(self.config_file)
            if config_path.exists():
                with open(config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            else:
                self.logger.warning("⚠️  ملف تكوين الدبابيس غير موجود")
                return {}
        except Exception as e:
            self.logger.error(f"خطأ في تحميل التكوين: {e}")
            return {}
    
    def setup_pin(self, pin, direction, initial=None, pull_up_down=None, description=""):
        """تهيئة دبوس GPIO"""
        try:
            if direction.upper() == 'OUT':
                if initial is not None:
                    GPIO.setup(pin, GPIO.OUT, initial=initial)
                else:
                    GPIO.setup(pin, GPIO.OUT)
                
                self.pin_states[pin] = GPIO.input(pin)
                self.logger.info(f"📌 تهيئة دبوس {pin} كإخراج | الوصف: {description}")
                
            elif direction.upper() == 'IN':
                if pull_up_down:
                    if pull_up_down.upper() == 'PUD_UP':
                        GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
                    elif pull_up_down.upper() == 'PUD_DOWN':
                        GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
                    else:
                        GPIO.setup(pin, GPIO.IN)
                else:
                    GPIO.setup(pin, GPIO.IN)
                
                self.pin_states[pin] = GPIO.input(pin)
                self.logger.info(f"📌 تهيئة دبوس {pin} كإدخال | الوصف: {description}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"❌ فشل تهيئة الدبوس {pin}: {e}")
            return False
    
    def setup_pwm(self, pin, frequency=1000, initial_duty=0, description=""):
        """تهيئة PWM على دبوس"""
        try:
            # تأكد من أن الدبوس كمخرج أولاً
            self.setup_pin(pin, 'OUT', initial=GPIO.LOW, description=description)
            
            # إنشاء كائن PWM
            pwm = GPIO.PWM(pin, frequency)
            pwm.start(initial_duty)
            
            self.pwm_objects[pin] = {
                'object': pwm,
                'frequency': frequency,
                'duty_cycle': initial_duty,
                'running': True
            }
            
            self.logger.info(f"📌 تهيئة PWM على دبوس {pin} | تردد: {frequency}Hz | الوصف: {description}")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ فشل تهيئة PWM على الدبوس {pin}: {e}")
            return False
    
    def set_pwm_duty(self, pin, duty_cycle):
        """تعيين دورة عمل PWM"""
        try:
            if pin in self.pwm_objects:
                pwm_obj = self.pwm_objects[pin]['object']
                pwm_obj.ChangeDutyCycle(duty_cycle)
                self.pwm_objects[pin]['duty_cycle'] = duty_cycle
                return True
            else:
                self.logger.warning(f"⚠️  PWM غير مهيأ على الدبوس {pin}")
                return False
        except Exception as e:
            self.logger.error(f"خطأ في تعيين دورة عمل PWM: {e}")
            return False
    
    def set_pwm_frequency(self, pin, frequency):
        """تعيين تردد PWM"""
        try:
            if pin in self.pwm_objects:
                # إيقاف PWM الحالي
                self.pwm_objects[pin]['object'].stop()
                
                # إنشاء PWM جديد بالتردد الجديد
                self.setup_pwm(pin, frequency, self.pwm_objects[pin]['duty_cycle'])
                return True
            else:
                return False
        except Exception as e:
            self.logger.error(f"خطأ في تعيين تردد PWM: {e}")
            return False
    
    def write_pin(self, pin, value):
        """كتابة قيمة إلى دبوس إخراج"""
        try:
            GPIO.output(pin, value)
            self.pin_states[pin] = value
            return True
        except Exception as e:
            self.logger.error(f"❌ فشل الكتابة على الدبوس {pin}: {e}")
            return False
    
    def read_pin(self, pin):
        """قراءة قيمة من دبوس إدخال"""
        try:
            value = GPIO.input(pin)
            self.pin_states[pin] = value
            return value
        except Exception as e:
            self.logger.error(f"❌ فشل القراءة من الدبوس {pin}: {e}")
            return None
    
    def toggle_pin(self, pin):
        """تبديل حالة دبوس"""
        try:
            current = self.read_pin(pin)
            new_value = not current
            self.write_pin(pin, new_value)
            return new_value
        except Exception as e:
            self.logger.error(f"❌ فشل تبديل الدبوس {pin}: {e}")
            return None
    
    def pulse_pin(self, pin, duration=0.1):
        """إرسال نبضة على دبوس"""
        try:
            # تخزين الحالة الأصلية
            original_state = self.read_pin(pin)
            
            # إرسال النبضة
            self.write_pin(pin, GPIO.HIGH)
            time.sleep(duration)
            self.write_pin(pin, GPIO.LOW)
            
            # العودة للحالة الأصلية إذا كانت HIGH
            if original_state:
                time.sleep(0.05)  # تأخير بسيط
                self.write_pin(pin, GPIO.HIGH)
            
            return True
        except Exception as e:
            self.logger.error(f"❌ فشل إرسال نبضة على الدبوس {pin}: {e}")
            return False
    
    def add_event_detection(self, pin, edge, callback=None, bouncetime=200, debounce=True):
        """إضافة كشف حدث على دبوس"""
        try:
            # تعيين حافة الحدث
            if edge.upper() == 'RISING':
                gpio_edge = GPIO.RISING
            elif edge.upper() == 'FALLING':
                gpio_edge = GPIO.FALLING
            elif edge.upper() == 'BOTH':
                gpio_edge = GPIO.BOTH
            else:
                self.logger.error(f"❌ حافة غير صالحة: {edge}")
                return False
            
            # تخزين callback
            if callback:
                self.pin_callbacks[pin] = callback
            
            # إضافة كشف الحدث
            GPIO.add_event_detect(pin, gpio_edge, 
                                 callback=self._event_callback,
                                 bouncetime=bouncetime)
            
            self.logger.info(f"📌 إضافة كشف حدث على الدبوس {pin} | الحافة: {edge}")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ فشل إضافة كشف حدث على الدبوس {pin}: {e}")
            return False
    
    def _event_callback(self, channel):
        """Callback للحدث"""
        try:
            state = GPIO.input(channel)
            edge = "RISING" if state else "FALLING"
            
            self.logger.debug(f"📡 حدث على الدبوس {channel} | الحافة: {edge} | الحالة: {state}")
            
            # استدعاء callback المخزن
            if channel in self.pin_callbacks:
                self.pin_callbacks[channel](channel, edge, state)
                
        except Exception as e:
            self.logger.error(f"خطأ في معالجة حدث GPIO: {e}")
    
    def setup_from_config(self, config_section):
        """تهيئة الدبابيس من قسم تكوين"""
        try:
            if config_section in self.pins_config:
                pins = self.pins_config[config_section]
                
                for pin_name, pin_config in pins.items():
                    if 'pin' in pin_config:
                        pin = pin_config['pin']
                        
                        if pin:  # إذا كان الدبوس معرف
                            direction = pin_config.get('direction', 'OUT')
                            initial = pin_config.get('initial')
                            pull_up_down = pin_config.get('pull_up_down')
                            description = pin_config.get('description', '')
                            
                            self.setup_pin(pin, direction, initial, pull_up_down, description)
                            
                            # إذا كان PWM
                            if 'pwm_frequency' in pin_config:
                                freq = pin_config['pwm_frequency']
                                duty = pin_config.get('initial_duty', 0)
                                self.setup_pwm(pin, freq, duty, description)
                
                self.logger.info(f"✅ تم تهيئة دبابيس قسم: {config_section}")
                return True
            else:
                self.logger.warning(f"⚠️  قسم التكوين غير موجود: {config_section}")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ فشل تهيئة من التكوين: {e}")
            return False
    
    def get_pin_status(self, pin):
        """الحصول على حالة دبوس"""
        try:
            if pin in self.pin_states:
                mode = "إخراج" if GPIO.gpio_function(pin) == GPIO.OUT else "إدخال"
                state = "HIGH" if self.pin_states[pin] else "LOW"
                
                status = {
                    'pin': pin,
                    'mode': mode,
                    'state': state,
                    'value': self.pin_states[pin]
                }
                
                if pin in self.pwm_objects:
                    status['pwm'] = {
                        'frequency': self.pwm_objects[pin]['frequency'],
                        'duty_cycle': self.pwm_objects[pin]['duty_cycle'],
                        'running': self.pwm_objects[pin]['running']
                    }
                
                return status
            else:
                return None
                
        except Exception as e:
            self.logger.error(f"خطأ في الحصول على حالة الدبوس: {e}")
            return None
    
    def get_all_status(self):
        """الحصول على حالة جميع الدبابيس"""
        status = {}
        for pin in self.pin_states.keys():
            status[pin] = self.get_pin_status(pin)
        return status
    
    def cleanup(self, pins=None):
        """تنظيف الدبابيس"""
        try:
            if pins:
                # تنظيف دبابيس محددة
                for pin in pins:
                    if pin in self.pwm_objects:
                        self.pwm_objects[pin]['object'].stop()
                        del self.pwm_objects[pin]
                    
                    if pin in self.pin_states:
                        del self.pin_states[pin]
                    
                    if pin in self.pin_callbacks:
                        GPIO.remove_event_detect(pin)
                        del self.pin_callbacks[pin]
                
                self.logger.info(f"🧹 تنظيف الدبابيس: {pins}")
            else:
                # تنظيف جميع الدبابيس
                for pin in list(self.pwm_objects.keys()):
                    self.pwm_objects[pin]['object'].stop()
                
                self.pwm_objects.clear()
                self.pin_states.clear()
                self.pin_callbacks.clear()
                
                GPIO.cleanup()
                self.logger.info("🧹 تنظيف جميع دبابيس GPIO")
            
            return True
            
        except Exception as e:
            self.logger.error(f"خطأ في تنظيف GPIO: {e}")
            return False
    
    def emergency_shutdown(self):
        """إغلاق طارئ لجميع الدبابيس"""
        try:
            self.logger.warning("🚨 إغلاق طارئ لـ GPIO")
            
            # إيقاف جميع PWM
            for pin, pwm_info in self.pwm_objects.items():
                pwm_info['object'].stop()
            
            # تعيين جميع مخارج GPIO إلى LOW
            for pin in self.pin_states:
                if GPIO.gpio_function(pin) == GPIO.OUT:
                    GPIO.output(pin, GPIO.LOW)
            
            self.logger.info("✅ تم الإغلاق الطارئ")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ فشل الإغلاق الطارئ: {e}")
            return False

# مثال للاستخدام
if __name__ == "__main__":
    import logging
    
    # إعداد التسجيل
    logging.basicConfig(level=logging.INFO)
    
    print("🔧 اختبار مدير GPIO")
    
    try:
        # إنشاء مدير GPIO
        gpio_mgr = GPIOManager()
        
        # تهيئة دبوس إخراج
        gpio_mgr.setup_pin(17, 'OUT', GPIO.LOW, description="اختبار الإخراج")
        
        # تهيئة دبوس إدخال
        gpio_mgr.setup_pin(27, 'IN', pull_up_down='PUD_UP', description="اختبار الإدخال")
        
        # تهيئة PWM
        gpio_mgr.setup_pwm(18, 1000, 50, description="اختبار PWM")
        
        # اختبار الكتابة
        print("💡 تشغيل LED على الدبوس 17")
        gpio_mgr.write_pin(17, GPIO.HIGH)
        time.sleep(1)
        
        print("💡 إطفاء LED")
        gpio_mgr.write_pin(17, GPIO.LOW)
        
        # اختبار PWM
        print("🎛️  اختبار PWM")
        for duty in [0, 25, 50, 75, 100, 75, 50, 25, 0]:
            gpio_mgr.set_pwm_duty(18, duty)
            print(f"  دورة عمل: {duty}%")
            time.sleep(0.5)
        
        # الحصول على الحالة
        status = gpio_mgr.get_all_status()
        print(f"📊 حالة الدبابيس: {status}")
        
        # تنظيف
        gpio_mgr.cleanup()
        
        print("✅ اختبار GPIO مكتمل")
        
    except Exception as e:
        print(f"❌ خطأ في الاختبار: {e}")
        import traceback
        traceback.print_exc()