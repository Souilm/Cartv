#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
نظام تسجيل متقدم للنظام
"""

import logging
import logging.handlers
import json
import os
from datetime import datetime
from pathlib import Path

class SystemLogger:
    """مدير تسجيل النظام"""
    
    def __init__(self, app_name="CarSystem", log_dir="logs"):
        self.app_name = app_name
        self.log_dir = Path(log_dir)
        
        # إنشاء مجلد السجلات
        self.log_dir.mkdir(exist_ok=True)
        
        # إعداد التسجيل
        self.setup_logging()
    
    def setup_logging(self):
        """إعداد نظام التسجيل"""
        # إنشاء الـ logger الرئيسي
        self.logger = logging.getLogger(self.app_name)
        self.logger.setLevel(logging.DEBUG)
        
        # إزالة أي معالجات موجودة
        self.logger.handlers.clear()
        
        # معالج للطرفية
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_format = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_format)
        
        # معالج لملف السجل اليومي
        daily_file = self.log_dir / f"{self.app_name}_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(daily_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)
        
        # معالج للدوران (Rotating)
        rotating_handler = logging.handlers.RotatingFileHandler(
            self.log_dir / f"{self.app_name}.log",
            maxBytes=10485760,  # 10MB
            backupCount=10,
            encoding='utf-8'
        )
        rotating_handler.setLevel(logging.INFO)
        rotating_handler.setFormatter(file_format)
        
        # إضافة المعالجات
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)
        self.logger.addHandler(rotating_handler)
        
        # تسجيل بدء النظام
        self.logger.info(f"🚀 بدء تسجيل النظام: {self.app_name}")
    
    def log_system_event(self, event_type, message, data=None):
        """تسجيل حدث نظامي"""
        event_data = {
            'timestamp': datetime.now().isoformat(),
            'event_type': event_type,
            'message': message,
            'data': data or {}
        }
        
        # تسجيل بمستوى مختلف حسب نوع الحدث
        if event_type == 'ERROR':
            self.logger.error(f"{message} | بيانات: {json.dumps(data, ensure_ascii=False)}")
        elif event_type == 'WARNING':
            self.logger.warning(f"{message} | بيانات: {json.dumps(data, ensure_ascii=False)}")
        elif event_type == 'INFO':
            self.logger.info(f"{message} | بيانات: {json.dumps(data, ensure_ascii=False)}")
        else:
            self.logger.debug(f"{message} | بيانات: {json.dumps(data, ensure_ascii=False)}")
        
        # حفظ في ملف JSON منفصل
        self.save_event_to_json(event_data)
        
        return event_data
    
    def save_event_to_json(self, event_data):
        """حفظ الحدث في ملف JSON"""
        try:
            events_file = self.log_dir / f"events_{datetime.now().strftime('%Y%m%d')}.json"
            
            # تحميل الأحداث الحالية أو إنشاء قائمة جديدة
            events = []
            if events_file.exists():
                with open(events_file, 'r', encoding='utf-8') as f:
                    events = json.load(f)
            
            # إضافة الحدث الجديد
            events.append(event_data)
            
            # حفظ الملف
            with open(events_file, 'w', encoding='utf-8') as f:
                json.dump(events, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            self.logger.error(f"خطأ في حفظ الحدث: {e}")
    
    def get_log_stats(self):
        """الحصول على إحصائيات السجلات"""
        try:
            stats = {
                'total_logs': 0,
                'errors': 0,
                'warnings': 0,
                'last_error': None,
                'disk_usage': 0
            }
            
            # حساب أحجام الملفات
            total_size = 0
            for log_file in self.log_dir.glob("*.log"):
                if log_file.is_file():
                    total_size += log_file.stat().st_size
            
            stats['disk_usage'] = total_size
            
            # قراءة آخر ملف سجل
            latest_log = self.log_dir / f"{self.app_name}_{datetime.now().strftime('%Y%m%d')}.log"
            if latest_log.exists():
                with open(latest_log, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    stats['total_logs'] = len(lines)
                    
                    # حساب الأخطاء والتحذيرات
                    for line in lines:
                        if 'ERROR' in line:
                            stats['errors'] += 1
                            stats['last_error'] = line.strip()
                        elif 'WARNING' in line:
                            stats['warnings'] += 1
            
            return stats
            
        except Exception as e:
            self.logger.error(f"خطأ في حساب الإحصائيات: {e}")
            return {}
    
    def cleanup_old_logs(self, days_to_keep=30):
        """تنظيف السجلات القديمة"""
        try:
            cutoff_date = datetime.now().timestamp() - (days_to_keep * 86400)
            deleted_files = 0
            
            for log_file in self.log_dir.glob("*"):
                if log_file.is_file():
                    if log_file.stat().st_mtime < cutoff_date:
                        log_file.unlink()
                        deleted_files += 1
                        self.logger.info(f"حذف سجل قديم: {log_file.name}")
            
            self.logger.info(f"تم حذف {deleted_files} ملف سجل قديم")
            return deleted_files
            
        except Exception as e:
            self.logger.error(f"خطأ في تنظيف السجلات: {e}")
            return 0

# استخدام مباشر
if __name__ == "__main__":
    logger = SystemLogger("TestApp")
    
    # اختبار التسجيل
    logger.log_system_event('INFO', 'بدء اختبار النظام', {'version': '1.0.0'})
    logger.log_system_event('WARNING', 'تحذير اختباري', {'temp': 45})
    logger.log_system_event('ERROR', 'خطأ اختباري', {'code': 500})
    
    # عرض الإحصائيات
    stats = logger.get_log_stats()
    print(f"إحصائيات السجلات: {stats}")