#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
مدير إعدادات النظام
"""

import json
import yaml
import os
from pathlib import Path
from datetime import datetime

class ConfigManager:
    """إدارة إعدادات النظام"""
    
    def __init__(self, config_dir="config"):
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(exist_ok=True)
        
        # الإعدادات المخزنة مؤقتاً
        self.cache = {}
        self.last_modified = {}
    
    def load_config(self, config_name, default_config=None, file_format='json'):
        """تحميل إعدادات من ملف"""
        try:
            config_file = self.config_dir / f"{config_name}.{file_format}"
            
            # التحقق من التعديل الأخير
            current_mtime = config_file.stat().st_mtime if config_file.exists() else 0
            
            # إذا كانت محملة مسبقاً ولم تتغير
            if config_name in self.cache and self.last_modified.get(config_name) == current_mtime:
                return self.cache[config_name]
            
            # إذا كان الملف موجوداً
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    if file_format == 'json':
                        config = json.load(f)
                    elif file_format == 'yaml':
                        config = yaml.safe_load(f)
                    else:
                        raise ValueError(f"صيغة غير مدعومة: {file_format}")
                
                # تخزين في الكاش
                self.cache[config_name] = config
                self.last_modified[config_name] = current_mtime
                
                return config
            
            # إذا لم يكن الملف موجوداً وكان هناك إعدادات افتراضية
            elif default_config is not None:
                self.save_config(config_name, default_config, file_format)
                self.cache[config_name] = default_config
                return default_config
            
            else:
                raise FileNotFoundError(f"ملف الإعدادات غير موجود: {config_file}")
                
        except Exception as e:
            print(f"❌ خطأ في تحميل الإعدادات {config_name}: {e}")
            return default_config or {}
    
    def save_config(self, config_name, config_data, file_format='json'):
        """حفظ إعدادات إلى ملف"""
        try:
            config_file = self.config_dir / f"{config_name}.{file_format}"
            
            # إنشاء نسخة احتياطية إذا كان الملف موجوداً
            if config_file.exists():
                backup_file = self.config_dir / f"{config_name}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{file_format}"
                config_file.rename(backup_file)
            
            # حفظ الملف الجديد
            with open(config_file, 'w', encoding='utf-8') as f:
                if file_format == 'json':
                    json.dump(config_data, f, indent=4, ensure_ascii=False)
                elif file_format == 'yaml':
                    yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True)
            
            # تحديث الكاش
            self.cache[config_name] = config_data
            self.last_modified[config_name] = config_file.stat().st_mtime
            
            print(f"✅ تم حفظ الإعدادات: {config_name}")
            return True
            
        except Exception as e:
            print(f"❌ خطأ في حفظ الإعدادات {config_name}: {e}")
            return False
    
    def update_config(self, config_name, updates, file_format='json'):
        """تحديث إعدادات جزئي"""
        try:
            # تحميل الإعدادات الحالية
            current_config = self.load_config(config_name, file_format=file_format)
            
            # دمج التحديثات
            if isinstance(current_config, dict) and isinstance(updates, dict):
                self.deep_update(current_config, updates)
            else:
                current_config = updates
            
            # حفظ الإعدادات المحدثة
            return self.save_config(config_name, current_config, file_format)
            
        except Exception as e:
            print(f"❌ خطأ في تحديث الإعدادات {config_name}: {e}")
            return False
    
    def deep_update(self, original, updates):
        """تحديث متداخل للقاموس"""
        for key, value in updates.items():
            if key in original and isinstance(original[key], dict) and isinstance(value, dict):
                self.deep_update(original[key], value)
            else:
                original[key] = value
    
    def get_config_value(self, config_name, key_path, default=None, file_format='json'):
        """الحصول على قيمة محددة من الإعدادات"""
        try:
            config = self.load_config(config_name, file_format=file_format)
            
            # تقسيم المسار
            keys = key_path.split('.')
            value = config
            
            for key in keys:
                if isinstance(value, dict) and key in value:
                    value = value[key]
                else:
                    return default
            
            return value
            
        except Exception as e:
            print(f"❌ خطأ في قراءة القيمة {key_path}: {e}")
            return default
    
    def set_config_value(self, config_name, key_path, value, file_format='json'):
        """تعيين قيمة محددة في الإعدادات"""
        try:
            config = self.load_config(config_name, file_format=file_format)
            
            # تقسيم المسار
            keys = key_path.split('.')
            current = config
            
            # التنقل إلى المكان الصحيح
            for i, key in enumerate(keys[:-1]):
                if key not in current or not isinstance(current[key], dict):
                    current[key] = {}
                current = current[key]
            
            # تعيين القيمة
            current[keys[-1]] = value
            
            # حفظ الإعدادات المحدثة
            return self.save_config(config_name, config, file_format)
            
        except Exception as e:
            print(f"❌ خطأ في تعيين القيمة {key_path}: {e}")
            return False
    
    def list_configs(self):
        """عرض قائمة ملفات الإعدادات"""
        configs = []
        for file in self.config_dir.glob("*"):
            if file.is_file():
                configs.append({
                    'name': file.stem,
                    'format': file.suffix[1:],
                    'size': file.stat().st_size,
                    'modified': datetime.fromtimestamp(file.stat().st_mtime)
                })
        return configs
    
    def export_config(self, config_name, export_format='json'):
        """تصدير الإعدادات بصيغة مختلفة"""
        try:
            config = self.load_config(config_name)
            
            if export_format == 'json':
                return json.dumps(config, indent=4, ensure_ascii=False)
            elif export_format == 'yaml':
                return yaml.dump(config, default_flow_style=False, allow_unicode=True)
            else:
                raise ValueError(f"صيغة تصدير غير مدعومة: {export_format}")
                
        except Exception as e:
            print(f"❌ خطأ في تصدير الإعدادات: {e}")
            return None
    
    def validate_config(self, config_name, schema=None):
        """التحقق من صحة الإعدادات"""
        try:
            config = self.load_config(config_name)
            
            if schema:
                # تنفيذ التحقق باستخدام Schema
                return self.validate_with_schema(config, schema)
            else:
                # تحقق أساسي
                return self.basic_validation(config)
                
        except Exception as e:
            print(f"❌ خطأ في التحقق من الإعدادات: {e}")
            return False
    
    def basic_validation(self, config):
        """تحقق أساسي من الإعدادات"""
        if not isinstance(config, dict):
            return False
        
        # يمكن إضافة قواعد تحقق إضافية هنا
        return True
    
    def validate_with_schema(self, config, schema):
        """التحقق باستخدام مخطط محدد"""
        # تنفيذ بسيط للتحقق
        # يمكن استبداله بمكتبة مثل jsonschema
        try:
            for key, rules in schema.items():
                if key not in config:
                    if rules.get('required', False):
                        return False, f"المفتاح {key} مطلوب"
                else:
                    value_type = rules.get('type', 'any')
                    if value_type != 'any' and not isinstance(config[key], eval(value_type)):
                        return False, f"نوع {key} غير صحيح"
            
            return True, "الإعدادات صالحة"
            
        except Exception as e:
            return False, f"خطأ في التحقق: {e}"

# مثال للاستخدام
if __name__ == "__main__":
    config_mgr = ConfigManager()
    
    # إعدادات افتراضية
    default_settings = {
        'system': {
            'name': 'السيارة الذكية',
            'version': '1.0.0',
            'auto_start': True
        },
        'can_bus': {
            'enabled': True,
            'channel': 'can0'
        }
    }
    
    # حفظ الإعدادات
    config_mgr.save_config('car_settings', default_settings)
    
    # تحميل الإعدادات
    settings = config_mgr.load_config('car_settings')
    print(f"الإعدادات المحملة: {settings}")
    
    # تحديث جزئي
    config_mgr.update_config('car_settings', {
        'system': {
            'language': 'ar'
        }
    })
    
    # قراءة قيمة محددة
    language = config_mgr.get_config_value('car_settings', 'system.language')
    print(f"اللغة: {language}")
    
    # تعيين قيمة جديدة
    config_mgr.set_config_value('car_settings', 'system.volume', 80)
    
    # عرض قائمة الملفات
    configs = config_mgr.list_configs()
    print(f"ملفات الإعدادات: {configs}")