#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
نظام مراقبة OBD-II للسيارة
"""

import obd
import logging
import time
from datetime import datetime
from pathlib import Path

class OBD2Monitor:
    """مراقبة وقراءة بيانات OBD-II"""
    
    def __init__(self, port='auto', baudrate=38400):
        self.logger = logging.getLogger("OBD2")
        self.port = port
        self.baudrate = baudrate
        self.running = False
        
        # بيانات OBD
        self.obd_data = {
            'connected': False,
            'protocol': None,
            'commands_supported': [],
            'live_data': {}
        }
        
        # اتصال OBD
        self.connection = None
        self.setup_obd_connection()
    
    def setup_obd_connection(self):
        """إعداد اتصال OBD-II"""
        try:
            if self.port == 'auto':
                self.connection = obd.OBD()  # اكتشاف تلقائي
            else:
                self.connection = obd.OBD(portstr=self.port, baudrate=self.baudrate)
            
            if self.connection.status() == obd.OBDStatus.CAR_CONNECTED:
                self.obd_data['connected'] = True
                self.obd_data['protocol'] = self.connection.protocol_name()
                self.obd_data['commands_supported'] = [cmd.name for cmd in self.connection.supported_commands]
                
                self.logger.info(f"✅ متصل بالسيارة عبر OBD-II")
                self.logger.info(f"   البروتوكول: {self.obd_data['protocol']}")
                self.logger.info(f"   الأوامر المدعومة: {len(self.obd_data['commands_supported'])}")
            else:
                self.logger.warning("⚠️  السيارة غير متصلة عبر OBD-II")
                self.obd_data['connected'] = False
                
        except Exception as e:
            self.logger.error(f"❌ فشل اتصال OBD-II: {e}")
            self.connection = None
            self.obd_data['connected'] = False
    
    def get_live_data(self):
        """جلب البيانات الحية من السيارة"""
        if not self.obd_data['connected'] or not self.connection:
            return self.obd_data['live_data']
        
        try:
            # أوامر أساسية
            commands = {
                'rpm': obd.commands.RPM,
                'speed': obd.commands.SPEED,
                'coolant_temp': obd.commands.COOLANT_TEMP,
                'fuel_level': obd.commands.FUEL_LEVEL,
                'throttle': obd.commands.THROTTLE_POS,
                'engine_load': obd.commands.ENGINE_LOAD,
                'maf': obd.commands.MAF,
                'intake_temp': obd.commands.INTAKE_TEMP,
                'timing_advance': obd.commands.TIMING_ADVANCE,
                'run_time': obd.commands.RUN_TIME,
                'distance': obd.commands.DISTANCE_W_MIL
            }
            
            # جلب البيانات
            for key, cmd in commands.items():
                try:
                    response = self.connection.query(cmd)
                    if not response.is_null():
                        self.obd_data['live_data'][key] = response.value.magnitude
                except:
                    pass
            
            # إضافة البيانات المحسوبة
            if 'rpm' in self.obd_data['live_data'] and 'speed' in self.obd_data['live_data']:
                rpm = self.obd_data['live_data']['rpm']
                speed = self.obd_data['live_data']['speed']
                
                # حساب معدل استهلاك الوقود (تقريبي)
                if rpm > 0 and speed > 0:
                    fuel_rate = (rpm * 0.0001) + (speed * 0.01)
                    self.obd_data['live_data']['fuel_rate'] = round(fuel_rate, 2)
            
            return self.obd_data['live_data']
            
        except Exception as e:
            self.logger.error(f"خطأ في قراءة بيانات OBD: {e}")
            return {}
    
    def read_trouble_codes(self):
        """قراءة رموز الأعطال (DTC)"""
        if not self.obd_data['connected']:
            return []
        
        try:
            response = self.connection.query(obd.commands.GET_DTC)
            if not response.is_null():
                return response.value
            return []
        except:
            return []
    
    def clear_trouble_codes(self):
        """مسح رموز الأعطال"""
        if not self.obd_data['connected']:
            return False
        
        try:
            response = self.connection.query(obd.commands.CLEAR_DTC)
            return not response.is_null()
        except:
            return False
    
    def save_obd_data(self):
        """حفظ بيانات OBD إلى ملف"""
        try:
            log_file = Path(f"logs/obd_data_{datetime.now().strftime('%Y%m%d')}.csv")
            
            # إنشاء الرأس إذا كان الملف جديداً
            if not log_file.exists():
                headers = ['timestamp'] + list(self.obd_data['live_data'].keys())
                with open(log_file, 'w', encoding='utf-8') as f:
                    f.write(','.join(headers) + '\n')
            
            # إضافة البيانات
            with open(log_file, 'a', encoding='utf-8') as f:
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                values = [str(self.obd_data['live_data'].get(key, '')) 
                         for key in self.obd_data['live_data'].keys()]
                f.write(timestamp + ',' + ','.join(values) + '\n')
                        
        except Exception as e:
            self.logger.error(f"خطأ في حفظ بيانات OBD: {e}")
    
    def start(self):
        """بدء مراقبة OBD"""
        self.logger.info("📡 بدء مراقبة OBD-II...")
        self.running = True
        
        try:
            while self.running:
                # تحديث البيانات
                self.get_live_data()
                
                # حفظ البيانات كل دقيقة
                if int(time.time()) % 60 == 0:
                    self.save_obd_data()
                    
                    # عرض البيانات
                    if self.obd_data['live_data']:
                        self.logger.info(f"📊 بيانات OBD: "
                                       f"RPM={self.obd_data['live_data'].get('rpm', 'N/A')}, "
                                       f"سرعة={self.obd_data['live_data'].get('speed', 'N/A')}")
                
                time.sleep(2)  # تحديث كل ثانيتين
                
        except KeyboardInterrupt:
            self.logger.info("إيقاف مراقبة OBD-II")
        except Exception as e:
            self.logger.error(f"خطأ في مراقبة OBD: {e}")
        finally:
            self.stop()
    
    def stop(self):
        """إيقاف نظام OBD"""
        self.logger.info("إيقاف نظام OBD-II")
        self.running = False
        
        if self.connection:
            self.connection.close()
    
    @property
    def is_running(self):
        return self.running
    
    def get_status(self):
        """الحصول على حالة النظام"""
        return {
            'connected': self.obd_data['connected'],
            'protocol': self.obd_data['protocol'],
            'supported_commands': len(self.obd_data['commands_supported']),
            'live_data': self.obd_data['live_data']
        }

if __name__ == "__main__":
    # اختبار النظام
    import logging
    
    logging.basicConfig(level=logging.INFO)
    monitor = OBD2Monitor()
    
    if monitor.obd_data['connected']:
        print("بيانات السيارة:")
        data = monitor.get_live_data()
        for key, value in data.items():
            print(f"  {key}: {value}")
    else:
        print("⚠️  لم يتم العثور على اتصال OBD-II")