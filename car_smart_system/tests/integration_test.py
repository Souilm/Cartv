#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
اختبار تكامل النظام الكامل
"""

import unittest
import sys
import os
from pathlib import Path

# إضافة مسار src
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

class TestCarSystem(unittest.TestCase):
    """اختبار نظام السيارة الذكية"""
    
    def test_imports(self):
        """اختبار استيراد المكتبات"""
        import_list = [
            'can_bus.can_bus_reader',
            'obd2.obd2_monitor',
            'power_management.smart_shutdown',
            'camera.rear_camera',
            'cooling.cooling_system',
            'audio.audio_dsp',
            'utils.logger',
            'utils.config_manager'
        ]
        
        for module in import_list:
            with self.subTest(module=module):
                try:
                    __import__(module)
                    self.assertTrue(True)
                except ImportError as e:
                    self.fail(f"لا يمكن استيراد {module}: {e}")
    
    def test_config_files(self):
        """اختبار وجود ملفات التكوين"""
        config_dir = Path('config')
        required_files = [
            'settings.json',
            'pins_config.json'
        ]
        
        for file in required_files:
            with self.subTest(file=file):
                config_file = config_dir / file
                self.assertTrue(config_file.exists(), f"ملف {file} غير موجود")
    
    def test_directory_structure(self):
        """اختبار هيكل المجلدات"""
        required_dirs = [
            'src',
            'config',
            'logs',
            'data',
            'scripts',
            'tests'
        ]
        
        for directory in required_dirs:
            with self.subTest(directory=directory):
                self.assertTrue(Path(directory).exists(), f"مجلد {directory} غير موجود")
    
    def test_main_file(self):
        """اختبار ملف main.py"""
        main_file = Path('main.py')
        self.assertTrue(main_file.exists(), "ملف main.py غير موجود")
        self.assertTrue(main_file.stat().st_size > 0, "ملف main.py فارغ")
    
    def test_requirements_file(self):
        """اختبار ملف المتطلبات"""
        req_file = Path('requirements.txt')
        self.assertTrue(req_file.exists(), "ملف requirements.txt غير موجود")
        
        # التحقق من وجود مكتبات أساسية
        required_libs = [
            'RPi.GPIO',
            'python-can',
            'python-obd',
            'opencv-python',
            'flask'
        ]
        
        with open(req_file, 'r') as f:
            content = f.read()
            
        for lib in required_libs:
            with self.subTest(lib=lib):
                self.assertIn(lib, content, f"المكتبة {lib} غير موجودة في requirements.txt")

class TestSystemComponents(unittest.TestCase):
    """اختبار المكونات الفردية"""
    
    def test_can_bus_simulation(self):
        """اختبار محاكاة CAN Bus"""
        from can_bus.can_bus_reader import CANBusReader
        
        reader = CANBusReader(channel='virtual')
        self.assertIsNotNone(reader)
        self.assertFalse(reader.connected)  # المحاكاة غير متصلة فعلياً
        
        data = reader.get_data()
        self.assertIsInstance(data, dict)
        self.assertIn('rpm', data)
        self.assertIn('speed', data)
    
    def test_config_manager(self):
        """اختبار مدير الإعدادات"""
        from utils.config_manager import ConfigManager
        
        config_mgr = ConfigManager('config')
        
        # اختبار حفظ وتحمل
        test_config = {'test': {'value': 123}}
        config_mgr.save_config('test_config', test_config)
        
        loaded = config_mgr.load_config('test_config')
        self.assertEqual(loaded, test_config)
        
        # تنظيف
        (Path('config') / 'test_config.json').unlink(missing_ok=True)
    
    def test_logger_creation(self):
        """اختبار إنشاء المسجل"""
        from utils.logger import SystemLogger
        
        logger = SystemLogger('TestLogger', 'test_logs')
        self.assertIsNotNone(logger.logger)
        
        # تنظيف
        import shutil
        if Path('test_logs').exists():
            shutil.rmtree('test_logs')

def run_all_tests():
    """تشغيل جميع الاختبارات"""
    # إنشاء مجلدات الاختبار
    Path('test_logs').mkdir(exist_ok=True)
    Path('test_config').mkdir(exist_ok=True)
    
    # تشغيل الاختبارات
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestCarSystem))
    suite.addTests(loader.loadTestsFromTestCase(TestSystemComponents))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # تنظيف بعد الاختبار
    import shutil
    if Path('test_logs').exists():
        shutil.rmtree('test_logs')
    if Path('test_config').exists():
        shutil.rmtree('test_config')
    
    return result.wasSuccessful()

if __name__ == '__main__':
    print("🚗 بدء اختبارات نظام السيارة الذكية...")
    print("="*50)
    
    success = run_all_tests()
    
    print("="*50)
    if success:
        print("✅ جميع الاختبارات نجحت!")
        sys.exit(0)
    else:
        print("❌ بعض الاختبارات فشلت")
        sys.exit(1)