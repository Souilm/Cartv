#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
النظام الرئيسي للسيارة الذكية - نسخة الرازبيري باي
الإصدار: 2.0.0
"""

import os
import sys
import time
import signal
import logging
import threading
import json
from datetime import datetime
from pathlib import Path

# إضافة مسار src إلى النظام
sys.path.insert(0, str(Path(__file__).parent / 'src'))

class CarSmartSystem:
    """
    النظام الرئيسي الذي يدير جميع أنظمة السيارة على الرازبيري باي
    """
    
    VERSION = "2.0.0"
    
    def __init__(self, config_file="config/settings.json"):
        self.config_file = config_file
        self.running = True
        self.systems = {}
        self.threads = {}
        self.start_time = datetime.now()
        
        # إعداد المسارات
        self.setup_paths()
        
        # إعداد التسجيل
        self.setup_logging()
        
        # تحميل الإعدادات
        self.config = self.load_config()
        
        # تهيئة GPIO
        self.setup_gpio()
        
        # بيانات النظام
        self.system_data = {
            'car_status': 'OFF',
            'battery_voltage': 12.6,
            'cpu_temp': 0.0,
            'uptime': 0,
            'errors': []
        }
        
        self.show_banner()
    
    def setup_paths(self):
        """إعداد مسارات النظام"""
        paths = ['logs', 'config', 'backups', 'data']
        for path in paths:
            Path(path).mkdir(exist_ok=True)
    
    def setup_logging(self):
        """إعداد نظام التسجيل"""
        log_file = f"logs/car_system_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file, encoding='utf-8'),
                logging.StreamHandler(),
                logging.handlers.RotatingFileHandler(
                    'logs/car_system.log',
                    maxBytes=10485760,  # 10MB
                    backupCount=5
                )
            ]
        )
        
        self.logger = logging.getLogger("CarSystem")
        self.logger.info(f"🚗 بدء نظام السيارة الذكية v{self.VERSION}")
    
    def load_config(self):
        """تحميل إعدادات النظام"""
        config_path = Path(self.config_file)
        
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.error(f"خطأ في تحميل الإعدادات: {e}")
        
        # الإعدادات الافتراضية للرازبيري باي
        default_config = {
            "system": {
                "name": "السيارة الذكية",
                "version": self.VERSION,
                "language": "ar",
                "platform": "raspberry_pi",
                "auto_start": True,
                "web_interface": True,
                "web_port": 5000
            },
            "hardware": {
                "can_bus": {"chip": "MCP2515", "interrupt_pin": 25},
                "obd2": {"adapter": "ELM327", "interface": "USB"},
                "camera": {"type": "CSI", "resolution": "1920x1080"},
                "display": {"type": "7inch", "touch": True}
            },
            "can_bus": {
                "enabled": True,
                "interface": "socketcan",
                "channel": "can0",
                "baudrate": 500000,
                "monitor_ids": ["0x0C6", "0x103", "0x126", "0x201"]
            },
            "obd2": {
                "enabled": True,
                "auto_detect": True,
                "port": "/dev/ttyUSB0",
                "baudrate": 38400,
                "commands": ["RPM", "SPEED", "COOLANT_TEMP", "FUEL_LEVEL"]
            },
            "camera": {
                "enabled": True,
                "camera_type": "csi",  # csi أو usb
                "resolution": "1920x1080",
                "fps": 30,
                "show_guidelines": True,
                "night_vision": True,
                "reverse_pin": 22,
                "trigger_delay": 0.5
            },
            "power": {
                "enabled": True,
                "acc_pin": 17,
                "relay_pin": 27,
                "shutdown_delay": 30,
                "min_voltage": 11.5,
                "max_voltage": 14.8,
                "voltage_check_interval": 60
            },
            "cooling": {
                "enabled": True,
                "fan_pin": 18,
                "temp_sensor_pin": 4,
                "temp_threshold": 55,
                "hysteresis": 5,
                "pwm_frequency": 25000,
                "max_fan_speed": 100
            },
            "audio": {
                "enabled": True,
                "output": "hdmi",  # hdmi أو jack أو usb
                "volume": 80,
                "equalizer": {
                    "bass": 5,
                    "mid": 3,
                    "treble": 4
                },
                "channels": 4,
                "sample_rate": 44100
            },
            "monitoring": {
                "update_interval": 2.0,
                "log_interval": 60,
                "save_interval": 300,
                "max_log_size": 1000000
            },
            "safety": {
                "max_cpu_temp": 80,
                "min_battery_voltage": 11.0,
                "auto_shutdown": True,
                "backup_on_shutdown": True
            }
        }
        
        # حفظ الإعدادات الافتراضية
        config_path.parent.mkdir(exist_ok=True)
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(default_config, f, indent=4, ensure_ascii=False)
        
        self.logger.info("تم إنشاء إعدادات افتراضية")
        return default_config
    
    def setup_gpio(self):
        """إعداد GPIO للرازبيري باي"""
        try:
            import RPi.GPIO as GPIO
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            self.logger.info("✅ GPIO جاهز")
            self.gpio_available = True
        except Exception as e:
            self.logger.warning(f"⚠️  GPIO غير متاح: {e}")
            self.gpio_available = False
    
    def show_banner(self):
        """عرض شعار النظام"""
        banner = f"""
        {'='*60}
        🚗  نظام السيارة الذكية - الإصدار {self.VERSION}
        {'='*60}
        📍 المنصة: Raspberry Pi
        🕒 الوقت: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        ⚙️  الوضع: {'تطوير' if 'dev' in sys.argv else 'تشغيل'}
        {'='*60}
        """
        print(banner)
    
    def initialize_systems(self):
        """تهيئة جميع الأنظمة"""
        self.logger.info("🔧 جاري تهيئة الأنظمة...")
        
        systems_initialized = 0
        
        # 1. نظام CAN Bus
        if self.config['can_bus']['enabled']:
            try:
                from can_bus.can_bus_reader import CANBusReader
                self.systems['can_bus'] = CANBusReader(
                    channel=self.config['can_bus']['channel'],
                    bustype=self.config['can_bus']['interface'],
                    baudrate=self.config['can_bus']['baudrate']
                )
                self.logger.info("✅ نظام CAN Bus جاهز")
                systems_initialized += 1
            except Exception as e:
                self.logger.error(f"❌ فشل تهيئة CAN Bus: {e}")
                self.system_data['errors'].append(f"CAN Bus: {e}")
        
        # 2. نظام OBD-II
        if self.config['obd2']['enabled']:
            try:
                from obd2.obd2_monitor import OBD2Monitor
                self.systems['obd2'] = OBD2Monitor(
                    port=self.config['obd2']['port'],
                    baudrate=self.config['obd2']['baudrate']
                )
                self.logger.info("✅ نظام OBD-II جاهز")
                systems_initialized += 1
            except Exception as e:
                self.logger.error(f"❌ فشل تهيئة OBD-II: {e}")
                self.system_data['errors'].append(f"OBD-II: {e}")
        
        # 3. نظام الكاميرا
        if self.config['camera']['enabled']:
            try:
                from camera.rear_camera import RearCameraSystem
                self.systems['camera'] = RearCameraSystem(
                    reverse_pin=self.config['camera']['reverse_pin'],
                    camera_type=self.config['camera']['camera_type'],
                    resolution=self.config['camera']['resolution']
                )
                self.logger.info("✅ نظام الكاميرا جاهز")
                systems_initialized += 1
            except Exception as e:
                self.logger.error(f"❌ فشل تهيئة الكاميرا: {e}")
                self.system_data['errors'].append(f"الكاميرا: {e}")
        
        # 4. نظام إدارة الطاقة
        if self.config['power']['enabled'] and self.gpio_available:
            try:
                from power_management.smart_shutdown import PowerManager
                self.systems['power'] = PowerManager(
                    acc_pin=self.config['power']['acc_pin'],
                    relay_pin=self.config['power']['relay_pin'],
                    shutdown_delay=self.config['power']['shutdown_delay']
                )
                self.logger.info("✅ نظام الطاقة جاهز")
                systems_initialized += 1
            except Exception as e:
                self.logger.error(f"❌ فشل تهيئة الطاقة: {e}")
                self.system_data['errors'].append(f"الطاقة: {e}")
        
        # 5. نظام التبريد
        if self.config['cooling']['enabled'] and self.gpio_available:
            try:
                from cooling.cooling_system import CoolingSystem
                self.systems['cooling'] = CoolingSystem(
                    fan_pin=self.config['cooling']['fan_pin'],
                    temp_sensor_pin=self.config['cooling']['temp_sensor_pin'],
                    temp_threshold=self.config['cooling']['temp_threshold']
                )
                self.logger.info("✅ نظام التبريد جاهز")
                systems_initialized += 1
            except Exception as e:
                self.logger.error(f"❌ فشل تهيئة التبريد: {e}")
                self.system_data['errors'].append(f"التبريد: {e}")
        
        # 6. نظام الصوت
        if self.config['audio']['enabled']:
            try:
                from audio.audio_dsp import AudioSystem
                self.systems['audio'] = AudioSystem(
                    output=self.config['audio']['output'],
                    volume=self.config['audio']['volume'],
                    eq_settings=self.config['audio']['equalizer']
                )
                self.logger.info("✅ نظام الصوت جاهز")
                systems_initialized += 1
            except Exception as e:
                self.logger.error(f"❌ فشل تهيئة الصوت: {e}")
                self.system_data['errors'].append(f"الصوت: {e}")
        
        self.logger.info(f"🎯 تم تهيئة {systems_initialized}/6 أنظمة")
        return systems_initialized
    
    def start_systems(self):
        """بدء تشغيل جميع الأنظمة"""
        self.logger.info("▶️  بدء تشغيل الأنظمة...")
        
        for name, system in self.systems.items():
            try:
                thread = threading.Thread(
                    target=system.start,
                    name=f"Thread-{name}",
                    daemon=True
                )
                thread.start()
                self.threads[name] = thread
                self.logger.info(f"   ✅ {name}: يعمل")
                time.sleep(0.3)  # تأخير بين الأنظمة
            except Exception as e:
                self.logger.error(f"   ❌ {name}: فشل التشغيل - {e}")
        
        self.logger.info("✅ جميع الأنظمة تعمل")
    
    def start_web_interface(self):
        """بدء واجهة الويب"""
        if self.config['system']['web_interface']:
            try:
                from utils.web_interface import CarWebInterface
                web_thread = threading.Thread(
                    target=CarWebInterface,
                    args=(self.config['system']['web_port'],),
                    daemon=True
                )
                web_thread.start()
                self.logger.info(f"🌐 واجهة الويب جاهزة: http://0.0.0.0:{self.config['system']['web_port']}")
            except Exception as e:
                self.logger.warning(f"⚠️  لا يمكن بدء واجهة الويب: {e}")
    
    def monitor_system(self):
        """مراقبة حالة النظام"""
        self.logger.info("📊 بدء مراقبة النظام...")
        
        while self.running:
            try:
                # تحديث وقت التشغيل
                self.system_data['uptime'] = (datetime.now() - self.start_time).total_seconds()
                
                # قراءة حرارة المعالج
                self.read_cpu_temperature()
                
                # قراءة جهد البطارية (محاكاة/حقيقي)
                self.read_battery_voltage()
                
                # فحص حالة الأنظمة
                self.check_systems_status()
                
                # حفظ البيانات الدورية
                if int(time.time()) % self.config['monitoring']['save_interval'] == 0:
                    self.save_system_data()
                
                # تسجيل البيانات الدورية
                if int(time.time()) % self.config['monitoring']['log_interval'] == 0:
                    self.log_system_status()
                
                time.sleep(self.config['monitoring']['update_interval'])
                
            except Exception as e:
                self.logger.error(f"خطأ في المراقبة: {e}")
                time.sleep(5)
    
    def read_cpu_temperature(self):
        """قراءة درجة حرارة المعالج"""
        try:
            import subprocess
            result = subprocess.run(
                ['vcgencmd', 'measure_temp'],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                temp_str = result.stdout.strip()
                temp_value = float(temp_str.split('=')[1].split("'")[0])
                self.system_data['cpu_temp'] = temp_value
                
                # تحذير إذا كانت الحرارة عالية
                if temp_value > self.config['safety']['max_cpu_temp']:
                    self.logger.warning(f"🚨 حرارة عالية: {temp_value}°C")
        except Exception as e:
            self.logger.debug(f"لا يمكن قراءة حرارة المعالج: {e}")
    
    def read_battery_voltage(self):
        """قراءة جهد البطارية"""
        try:
            # محاكاة للاختبار - يمكن استبدالها بقراءة حقيقية
            import random
            self.system_data['battery_voltage'] = 12.0 + random.random() * 3
            
            # تحذير إذا كان الجهد منخفض
            if self.system_data['battery_voltage'] < self.config['safety']['min_battery_voltage']:
                self.logger.warning(f"⚠️  جهد البطارية منخفض: {self.system_data['battery_voltage']:.1f}V")
        except Exception as e:
            self.logger.debug(f"لا يمكن قراءة جهد البطارية: {e}")
    
    def check_systems_status(self):
        """فحص حالة الأنظمة"""
        for name, thread in self.threads.items():
            if not thread.is_alive():
                self.logger.warning(f"⚠️  النظام {name} توقف")
                # محاولة إعادة التشغيل
                try:
                    if name in self.systems:
                        new_thread = threading.Thread(
                            target=self.systems[name].start,
                            name=f"Thread-{name}-restart",
                            daemon=True
                        )
                        new_thread.start()
                        self.threads[name] = new_thread
                        self.logger.info(f"   🔄 {name}: أعيد تشغيله")
                except:
                    pass
    
    def save_system_data(self):
        """حفظ بيانات النظام"""
        try:
            data_file = f"data/system_data_{datetime.now().strftime('%Y%m%d')}.json"
            with open(data_file, 'a', encoding='utf-8') as f:
                data = {
                    'timestamp': datetime.now().isoformat(),
                    'uptime': self.system_data['uptime'],
                    'cpu_temp': self.system_data['cpu_temp'],
                    'battery_voltage': self.system_data['battery_voltage'],
                    'car_status': self.system_data['car_status'],
                    'active_systems': list(self.systems.keys())
                }
                f.write(json.dumps(data, ensure_ascii=False) + '\n')
        except Exception as e:
            self.logger.error(f"خطأ في حفظ البيانات: {e}")
    
    def log_system_status(self):
        """تسجيل حالة النظام"""
        uptime = self.system_data['uptime']
        hours = int(uptime // 3600)
        minutes = int((uptime % 3600) // 60)
        seconds = int(uptime % 60)
        
        self.logger.info(
            f"📈 حالة النظام: {hours:02d}:{minutes:02d}:{seconds:02d} | "
            f"🌡️  {self.system_data['cpu_temp']:.1f}°C | "
            f"🔋 {self.system_data['battery_voltage']:.1f}V | "
            f"🚗 {self.system_data['car_status']} | "
            f"🔧 {len(self.systems)} أنظمة"
        )
    
    def display_dashboard(self):
        """عرض لوحة التحكم في الطرفية"""
        try:
            os.system('clear')
            
            uptime = self.system_data['uptime']
            hours = int(uptime // 3600)
            minutes = int((uptime % 3600) // 60)
            seconds = int(uptime % 60)
            
            print("\n" + "="*60)
            print(f"🚗 لوحة قيادة السيارة الذكية - v{self.VERSION}")
            print("="*60)
            
            print(f"\n📊 حالة النظام:")
            print(f"   ⏱️  وقت التشغيل: {hours:02d}:{minutes:02d}:{seconds:02d}")
            print(f"   🌡️  حرارة المعالج: {self.system_data['cpu_temp']:.1f}°C")
            print(f"   🔋 جهد البطارية: {self.system_data['battery_voltage']:.1f}V")
            print(f"   🚗 حالة السيارة: {self.system_data['car_status']}")
            
            print(f"\n🔧 الأنظمة النشطة ({len(self.systems)}):")
            system_names = {
                'can_bus': 'CAN Bus',
                'obd2': 'OBD-II',
                'camera': 'الكاميرا',
                'power': 'الطاقة',
                'cooling': 'التبريد',
                'audio': 'الصوت'
            }
            
            for i, (name, system) in enumerate(self.systems.items(), 1):
                status = "🟢" if name in self.threads and self.threads[name].is_alive() else "🔴"
                display_name = system_names.get(name, name)
                print(f"   {i:2d}. {status} {display_name}")
            
            print(f"\n🧵 الخيوط النشطة ({len(self.threads)}):")
            for i, (name, thread) in enumerate(self.threads.items(), 1):
                status = "🟢" if thread.is_alive() else "🔴"
                print(f"   {i:2d}. {status} {name}")
            
            if self.system_data['errors']:
                print(f"\n❌ الأخطاء ({len(self.system_data['errors'])}):")
                for error in self.system_data['errors'][-5:]:  # آخر 5 أخطاء
                    print(f"   • {error}")
            
            print("\n" + "="*60)
            print("📌 الأوامر: (H) مساعدة  (Q) خروج  (R) إعادة تشغيل  (S) إيقاف")
            print("="*60)
            
        except Exception as e:
            # تجاهل أخطاء العرض في بعض الحالات
            pass
    
    def handle_keyboard_input(self):
        """معالجة إدخال لوحة المفاتيح"""
        try:
            import select
            import tty
            import termios
            import sys
            
            old_settings = termios.tcgetattr(sys.stdin)
            
            try:
                tty.setraw(sys.stdin.fileno())
                
                while self.running:
                    if select.select([sys.stdin], [], [], 0.1)[0]:
                        key = sys.stdin.read(1).lower()
                        
                        if key == 'q':  # خروج
                            self.logger.info("استقبال أمر الخروج")
                            self.shutdown()
                        elif key == 'r':  # إعادة تشغيل
                            self.logger.info("استقبال أمر إعادة التشغيل")
                            self.restart_systems()
                        elif key == 's':  # إيقاف
                            self.logger.info("استقبال أمر الإيقاف")
                            self.stop_systems()
                        elif key == 'h':  # مساعدة
                            self.show_help()
                        elif key == 'd':  // عرض لوحة التحكم
                            self.display_dashboard()
            
            finally:
                termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
                
        except Exception as e:
            # إذا فشل استقبال الأوامر، استمر بدونها
            while self.running:
                time.sleep(1)
    
    def show_help(self):
        """عرض قائمة الأوامر"""
        help_text = """
        🎮 أوامر التحكم:
        
        Q - خروج من النظام بأمان
        R - إعادة تشغيل جميع الأنظمة
        S - إيقاف الأنظمة مؤقتاً
        H - عرض هذه المساعدة
        D - عرض لوحة التحكم
        
        📊 معلومات النظام:
        
        • CAN Bus   : قراءة بيانات شبكة السيارة
        • OBD-II    : تشخيص وأعطال السيارة
        • الكاميرا  : كاميرا الرجوع الذكية
        • الطاقة    : إدارة البطارية والإغلاق الذكي
        • التبريد   : التحكم بدرجة حرارة النظام
        • الصوت     : معالجة وتوزيع الصوت
        
        🌐 الواجهة: http://localhost:5000
        """
        print(help_text)
    
    def stop_systems(self):
        """إيقاف جميع الأنظمة"""
        self.logger.info("⏸️  إيقاف الأنظمة...")
        
        # إيقاف بترتيب معين
        stop_order = ['audio', 'camera', 'obd2', 'can_bus', 'cooling', 'power']
        
        for name in stop_order:
            if name in self.systems:
                try:
                    if hasattr(self.systems[name], 'stop'):
                        self.systems[name].stop()
                        self.logger.info(f"   ⏹️  إيقاف {name}")
                except Exception as e:
                    self.logger.error(f"خطأ في إيقاف {name}: {e}")
    
    def restart_systems(self):
        """إعادة تشغيل الأنظمة"""
        self.logger.info("🔄 إعادة تشغيل الأنظمة...")
        
        # إيقاف الأنظمة أولاً
        self.stop_systems()
        time.sleep(2)
        
        # إعادة تهيئة
        self.initialize_systems()
        
        # بدء الأنظمة
        self.start_systems()
        
        self.logger.info("✅ تم إعادة التشغيل")
    
    def shutdown(self):
        """إغلاق النظام بأمان"""
        self.logger.info("🛑 بدء إغلاق النظام...")
        self.running = False
        
        # إيقاف الأنظمة
        self.stop_systems()
        
        # انتظار إنهاء الخيوط
        for name, thread in self.threads.items():
            if thread.is_alive():
                thread.join(timeout=5)
                self.logger.info(f"   ✓ {name}: تم الإغلاق")
        
        # تنظيف GPIO
        if self.gpio_available:
            try:
                import RPi.GPIO as GPIO
                GPIO.cleanup()
                self.logger.info("   ✓ GPIO: تم التنظيف")
            except:
                pass
        
        # حفظ حالة النظام النهائية
        self.save_system_data()
        
        self.logger.info(f"👋 إغلاق نظام السيارة الذكية v{self.VERSION}")
        time.sleep(2)
        
        # إذا كان في وضع التشغيل التلقائي، أغلق النظام
        if '--auto' in sys.argv:
            os.system('sudo shutdown -h now')
        else:
            sys.exit(0)
    
    def signal_handler(self, signum, frame):
        """معالج إشارات النظام"""
        signals = {
            signal.SIGINT: "SIGINT (Ctrl+C)",
            signal.SIGTERM: "SIGTERM",
            signal.SIGHUP: "SIGHUP"
        }
        signal_name = signals.get(signum, f"Signal {signum}")
        self.logger.info(f"📡 استقبال إشارة {signal_name}")
        self.shutdown()
    
    def run(self):
        """تشغيل النظام الرئيسي"""
        # إعداد معالجات الإشارات
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        signal.signal(signal.SIGHUP, self.signal_handler)
        
        # تهيئة الأنظمة
        systems_count = self.initialize_systems()
        
        if systems_count == 0:
            self.logger.error("❌ لم يتم تهيئة أي نظام!")
            return
        
        # بدء الأنظمة
        self.start_systems()
        
        # بدء واجهة الويب
        self.start_web_interface()
        
        # بدء مراقبة النظام في خيط منفصل
        monitor_thread = threading.Thread(
            target=self.monitor_system,
            name="System-Monitor",
            daemon=True
        )
        monitor_thread.start()
        
        # بدء استقبال الأوامر في خيط منفصل
        keyboard_thread = threading.Thread(
            target=self.handle_keyboard_input,
            name="Keyboard-Input",
            daemon=True
        )
        keyboard_thread.start()
        
        self.logger.info("🎯 النظام يعمل بشكل كامل!")
        print("\n" + "="*60)
        print("✅ النظام جاهز! اضغط H للمساعدة")
        print("="*60 + "\n")
        
        # عرض لوحة التحكم أول مرة
        self.display_dashboard()
        
        # الحلقة الرئيسية
        try:
            last_display_time = time.time()
            
            while self.running:
                # تحديث حالة السيارة
                self.update_car_status()
                
                # تحديث لوحة التحكم كل 5 ثواني
                current_time = time.time()
                if current_time - last_display_time >= 5:
                    self.display_dashboard()
                    last_display_time = current_time
                
                time.sleep(1)
                
        except KeyboardInterrupt:
            self.logger.info("استقبال Ctrl+C")
            self.shutdown()
        
        except Exception as e:
            self.logger.error(f"خطأ غير متوقع: {e}")
            self.shutdown()
    
    def update_car_status(self):
        """تحديث حالة السيارة"""
        # هذه دالة محاكاة - يمكن استبدالها بقراءة حقيقية من CAN Bus
        
        # محاكاة تغيير حالة ACC
        try:
            if self.gpio_available:
                import RPi.GPIO as GPIO
                acc_pin = self.config['power']['acc_pin']
                acc_state = GPIO.input(acc_pin)
                
                if acc_state == GPIO.HIGH and self.system_data['car_status'] != 'ON':
                    self.system_data['car_status'] = 'ON'
                    self.logger.info("🚗 السيارة مشغلة")
                elif acc_state == GPIO.LOW and self.system_data['car_status'] != 'OFF':
                    self.system_data['car_status'] = 'OFF'
                    self.logger.info("🔌 السيارة مطفأة")
        except:
            # محاكاة عشوائية للاختبار
            import random
            if random.random() < 0.01:  # 1% فرصة تغيير الحالة
                statuses = ['OFF', 'ACC', 'ON', 'STARTING']
                new_status = random.choice(statuses)
                if new_status != self.system_data['car_status']:
                    self.system_data['car_status'] = new_status
                    self.logger.debug(f"🔄 حالة السيارة: {new_status}")

def main():
    """الدالة الرئيسية"""
    # التحقق من صلاحيات root على Linux
    if os.name == 'posix' and os.geteuid() != 0:
        print("⚠️  يحتاج النظام إلى صلاحيات root على Raspberry Pi")
        print("   قم بتشغيل: sudo python main.py")
        sys.exit(1)
    
    # إنشاء وتشغيل النظام
    try:
        car_system = CarSmartSystem()
        car_system.run()
    except Exception as e:
        print(f"\n❌ خطأ فادح: {e}")
        import traceback
        traceback.print_exc()
        
        # حاول تشغيل نسخة طارئة
        try:
            print("\n🔄 تشغيل النسخة الطارئة...")
            from utils.emergency_mode import EmergencySystem
            emergency = EmergencySystem()
            emergency.run()
        except:
            print("\n💡 حاول:")
            print("1. sudo apt update && sudo apt upgrade")
            print("2. pip install -r requirements.txt")
            print("3. sudo python main.py --test")
        
        sys.exit(1)

if __name__ == "__main__":
    # معالجة وسائط سطر الأوامر
    if '--test' in sys.argv:
        print("🔧 وضع الاختبار...")
        # تفعيل وضع الاختبار
        os.environ['CAR_SYSTEM_MODE'] = 'TEST'
    elif '--auto' in sys.argv:
        print("🚗 وضع التشغيل التلقائي...")
        # تفعيل وضع التشغيل التلقائي
    
    main()