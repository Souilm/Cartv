#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
نظام قراءة بيانات CAN Bus للسيارة
"""

import can
import logging
import struct
import json
from datetime import datetime
from pathlib import Path

class CANBusReader:
    """قراءة وفك تشفير بيانات CAN Bus"""
    
    def __init__(self, channel='can0', bustype='socketcan', baudrate=500000):
        self.logger = logging.getLogger("CANBus")
        self.channel = channel
        self.bustype = bustype
        self.baudrate = baudrate
        self.running = False
        
        # بيانات السيارة
        self.car_data = {
            'rpm': 0,
            'speed': 0,
            'coolant_temp': 0,
            'fuel_level': 0,
            'throttle': 0,
            'engine_load': 0,
            'intake_temp': 0,
            'maf': 0,
            'gear': 'P',
            'odometer': 0
        }
        
        # تحميل معرفات CAN
        self.load_can_ids()
        
        # اتصال الـ CAN
        self.setup_can_bus()
    
    def load_can_ids(self):
        """تحميل معرفات CAN من ملف التكوين"""
        try:
            config_file = Path('config/can_ids.json')
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    self.can_ids = json.load(f)
            else:
                # معرفات افتراضية
                self.can_ids = {
                    'rpm': {'id': 0x0C6, 'position': [0, 1], 'formula': 'lambda x: (x[0] << 8 | x[1]) / 4'},
                    'speed': {'id': 0x0D0, 'position': [0], 'formula': 'lambda x: x[0]'},
                    'coolant_temp': {'id': 0x103, 'position': [0], 'formula': 'lambda x: x[0] - 40'},
                    'fuel_level': {'id': 0x125, 'position': [0], 'formula': 'lambda x: (x[0] * 100) / 255'}
                }
                self.logger.info("استخدام معرفات CAN افتراضية")
        except Exception as e:
            self.logger.error(f"خطأ في تحميل معرفات CAN: {e}")
    
    def setup_can_bus(self):
        """إعداد اتصال CAN Bus"""
        try:
            self.bus = can.interface.Bus(
                channel=self.channel,
                bustype=self.bustype,
                bitrate=self.baudrate
            )
            self.logger.info(f"✅ اتصال CAN Bus جاهز على {self.channel}")
            self.connected = True
        except Exception as e:
            self.logger.error(f"❌ فشل اتصال CAN Bus: {e}")
            self.bus = None
            self.connected = False
    
    def decode_message(self, msg):
        """فك تشفير رسالة CAN"""
        try:
            msg_id = hex(msg.arbitration_id)
            
            # البحث عن المعرف في القائمة
            for data_type, config in self.can_ids.items():
                if config['id'] == msg.arbitration_id:
                    if len(msg.data) >= max(config['position']) + 1:
                        # استخراج البايتات
                        data_bytes = [msg.data[pos] for pos in config['position']]
                        
                        # تطبيق الصيغة
                        formula = eval(config['formula'])
                        value = formula(data_bytes)
                        
                        # تحديث البيانات
                        self.car_data[data_type] = value
                        
                        # تسجيل البيانات المهمة
                        if data_type in ['rpm', 'speed', 'coolant_temp']:
                            self.logger.debug(f"{data_type}: {value}")
        
        except Exception as e:
            self.logger.debug(f"خطأ في فك تشفير الرسالة: {e}")
    
    def start(self):
        """بدء قراءة بيانات CAN"""
        if not self.connected:
            self.logger.warning("⚠️  CAN Bus غير متصل - استخدام المحاكاة")
            self.start_simulation()
            return
        
        self.logger.info("🚗 بدء قراءة بيانات CAN Bus...")
        self.running = True
        
        try:
            while self.running:
                msg = self.bus.recv(timeout=1)
                
                if msg:
                    self.decode_message(msg)
                    
                    # تسجيل البيانات كل 10 رسائل
                    if msg.arbitration_id % 10 == 0:
                        self.save_can_data()
                
        except KeyboardInterrupt:
            self.logger.info("إيقاف قراءة CAN Bus")
        except Exception as e:
            self.logger.error(f"خطأ في قراءة CAN Bus: {e}")
        finally:
            self.stop()
    
    def start_simulation(self):
        """بدء محاكاة بيانات CAN (للتطوير)"""
        import random
        import time
        
        self.logger.info("🔧 بدء محاكاة بيانات CAN Bus")
        self.running = True
        
        while self.running:
            # توليد بيانات محاكاة واقعية
            self.car_data['rpm'] = random.randint(800, 3500)
            self.car_data['speed'] = random.randint(0, 120)
            self.car_data['coolant_temp'] = random.randint(85, 105)
            self.car_data['fuel_level'] = random.randint(20, 95)
            self.car_data['throttle'] = random.randint(0, 100)
            
            # تغيير وضع القير عشوائياً
            if random.random() > 0.9:
                gears = ['P', 'R', 'N', 'D', 'S']
                self.car_data['gear'] = random.choice(gears)
            
            time.sleep(0.5)  # تحديث كل نصف ثانية
    
    def save_can_data(self):
        """حفظ بيانات CAN إلى ملف"""
        try:
            log_file = Path(f"logs/can_data_{datetime.now().strftime('%Y%m%d')}.csv")
            
            # إنشاء الرأس إذا كان الملف جديداً
            if not log_file.exists():
                with open(log_file, 'w', encoding='utf-8') as f:
                    f.write('timestamp,rpm,speed,coolant_temp,fuel_level,throttle,gear\n')
            
            # إضافة البيانات
            with open(log_file, 'a', encoding='utf-8') as f:
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                f.write(f"{timestamp},{self.car_data['rpm']},{self.car_data['speed']},"
                       f"{self.car_data['coolant_temp']},{self.car_data['fuel_level']},"
                       f"{self.car_data['throttle']},{self.car_data['gear']}\n")
                        
        except Exception as e:
            self.logger.error(f"خطأ في حفظ بيانات CAN: {e}")
    
    def stop(self):
        """إيقاف نظام CAN Bus"""
        self.logger.info("إيقاف نظام CAN Bus")
        self.running = False
        
        if self.bus:
            self.bus.shutdown()
    
    @property
    def is_running(self):
        return self.running
    
    def get_data(self):
        """الحصول على بيانات السيارة الحالية"""
        return self.car_data.copy()

if __name__ == "__main__":
    # اختبار النظام
    import time
    
    logging.basicConfig(level=logging.INFO)
    reader = CANBusReader(channel='virtual')
    
    try:
        reader.start()
    except KeyboardInterrupt:
        reader.stop()