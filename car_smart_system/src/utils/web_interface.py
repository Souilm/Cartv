#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
واجهة الويب لنظام السيارة الذكية
"""

from flask import Flask, render_template, jsonify, request, send_file
from flask_socketio import SocketIO, emit
from flask_cors import CORS
import logging
import json
import threading
import time
from datetime import datetime
from pathlib import Path

class CarWebInterface:
    """واجهة ويب للتحكم في النظام"""
    
    def __init__(self, port=5000, host='0.0.0.0', debug=False):
        self.logger = logging.getLogger("WebInterface")
        self.port = port
        self.host = host
        self.debug = debug
        
        # إنشاء تطبيق Flask
        self.app = Flask(__name__, 
                        template_folder='../web/templates',
                        static_folder='../web/static')
        
        # إعداد CORS
        CORS(self.app)
        
        # إعداد SocketIO
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        
        # بيانات النظام
        self.system_data = {
            'status': 'initializing',
            'connected_clients': 0,
            'last_update': None,
            'systems': {}
        }
        
        # إعداد المسارات
        self.setup_routes()
        
        # إعداد WebSocket events
        self.setup_websocket_events()
        
        self.logger.info(f"✅ واجهة الويب جاهزة | المنفذ: {port}")
    
    def setup_routes(self):
        """إعداد مسارات Flask"""
        
        @self.app.route('/')
        def index():
            """الصفحة الرئيسية"""
            return render_template('dashboard.html')
        
        @self.app.route('/dashboard')
        def dashboard():
            """لوحة التحكم"""
            return render_template('dashboard.html')
        
        @self.app.route('/settings')
        def settings():
            """صفحة الإعدادات"""
            return render_template('settings.html')
        
        @self.app.route('/logs')
        def logs_page():
            """صفحة السجلات"""
            return render_template('logs.html')
        
        @self.app.route('/api/system/status', methods=['GET'])
        def get_system_status():
            """الحصول على حالة النظام"""
            return jsonify(self.get_current_status())
        
        @self.app.route('/api/system/reboot', methods=['POST'])
        def reboot_system():
            """إعادة تشغيل النظام"""
            self.logger.warning("طلب إعادة تشغيل النظام")
            # يمكن إضافة منطق إعادة التشغيل الفعلي هنا
            return jsonify({'status': 'rebooting', 'message': 'جاري إعادة التشغيل'})
        
        @self.app.route('/api/system/shutdown', methods=['POST'])
        def shutdown_system():
            """إيقاف النظام"""
            self.logger.warning("طلب إيقاف النظام")
            # يمكن إضافة منطق الإيقاف الفعلي هنا
            return jsonify({'status': 'shutting_down', 'message': 'جاري الإيقاف'})
        
        @self.app.route('/api/can/status', methods=['GET'])
        def get_can_status():
            """الحصول على حالة CAN Bus"""
            # محاكاة بيانات
            can_data = {
                'connected': True,
                'channel': 'can0',
                'baudrate': 500000,
                'rpm': 1250,
                'speed': 65,
                'coolant_temp': 85,
                'fuel_level': 75,
                'status': 'active',
                'last_update': datetime.now().isoformat()
            }
            return jsonify(can_data)
        
        @self.app.route('/api/can/refresh', methods=['POST'])
        def refresh_can_data():
            """تحديث بيانات CAN"""
            self.logger.info("تحديث بيانات CAN Bus")
            return jsonify({'status': 'refreshed', 'timestamp': datetime.now().isoformat()})
        
        @self.app.route('/api/can/start', methods=['POST'])
        def start_can_bus():
            """بدء CAN Bus"""
            self.logger.info("بدء نظام CAN Bus")
            return jsonify({'status': 'started', 'message': 'تم بدء CAN Bus'})
        
        @self.app.route('/api/can/stop', methods=['POST'])
        def stop_can_bus():
            """إيقاف CAN Bus"""
            self.logger.info("إيقاف نظام CAN Bus")
            return jsonify({'status': 'stopped', 'message': 'تم إيقاف CAN Bus'})
        
        @self.app.route('/api/obd/status', methods=['GET'])
        def get_obd_status():
            """الحصول على حالة OBD-II"""
            obd_data = {
                'connected': True,
                'protocol': 'ISO 15765-4 (CAN 11/500)',
                'supported_commands': 42,
                'trouble_codes': [],
                'last_scan': datetime.now().isoformat()
            }
            return jsonify(obd_data)
        
        @self.app.route('/api/obd/scan', methods=['POST'])
        def scan_obd():
            """مسح أعطال OBD"""
            self.logger.info("مسح أعطال OBD-II")
            # محاكاة رموز أعطال
            trouble_codes = [
                {'code': 'P0300', 'description': 'Random/Multiple Cylinder Misfire Detected'},
                {'code': 'P0420', 'description': 'Catalyst System Efficiency Below Threshold'}
            ]
            return jsonify({'status': 'scanned', 'codes': trouble_codes})
        
        @self.app.route('/api/obd/clear', methods=['POST'])
        def clear_obd_codes():
            """مسح رموز الأعطال"""
            self.logger.info("مسح رموز أعطال OBD-II")
            return jsonify({'status': 'cleared', 'message': 'تم مسح رموز الأعطال'})
        
        @self.app.route('/api/camera/status', methods=['GET'])
        def get_camera_status():
            """الحصول على حالة الكاميرا"""
            camera_data = {
                'enabled': True,
                'active': False,
                'reverse_engaged': False,
                'resolution': '1920x1080',
                'fps': 30,
                'recording': False,
                'last_capture': None
            }
            return jsonify(camera_data)
        
        @self.app.route('/api/camera/start', methods=['POST'])
        def start_camera():
            """بدء الكاميرا"""
            self.logger.info("بدء نظام الكاميرا")
            return jsonify({'status': 'started', 'message': 'تم بدء الكاميرا'})
        
        @self.app.route('/api/camera/stop', methods=['POST'])
        def stop_camera():
            """إيقاف الكاميرا"""
            self.logger.info("إيقاف نظام الكاميرا")
            return jsonify({'status': 'stopped', 'message': 'تم إيقاف الكاميرا'})
        
        @self.app.route('/api/power/status', methods=['GET'])
        def get_power_status():
            """الحصول على حالة الطاقة"""
            power_data = {
                'battery_voltage': 12.6,
                'acc_state': True,
                'system_status': 'running',
                'shutdown_pending': False,
                'shutdown_countdown': 0,
                'last_check': datetime.now().isoformat()
            }
            return jsonify(power_data)
        
        @self.app.route('/api/logs/recent', methods=['GET'])
        def get_recent_logs():
            """الحصول على آخر السجلات"""
            try:
                log_file = Path('logs/car_system.log')
                if log_file.exists():
                    with open(log_file, 'r', encoding='utf-8') as f:
                        lines = f.readlines()[-50:]  # آخر 50 سطر
                    return jsonify({'logs': lines})
                else:
                    return jsonify({'logs': []})
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/config', methods=['GET'])
        def get_config():
            """الحصول على الإعدادات"""
            try:
                config_file = Path('config/settings.json')
                if config_file.exists():
                    with open(config_file, 'r', encoding='utf-8') as f:
                        config = json.load(f)
                    return jsonify(config)
                else:
                    return jsonify({'error': 'ملف الإعدادات غير موجود'}), 404
            except Exception as e:
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/api/config', methods=['POST'])
        def update_config():
            """تحديث الإعدادات"""
            try:
                config_data = request.json
                config_file = Path('config/settings.json')
                
                # حفظ النسخة الاحتياطية
                backup_file = Path(f"config/settings_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
                if config_file.exists():
                    import shutil
                    shutil.copy2(config_file, backup_file)
                
                # حفظ التكوين الجديد
                with open(config_file, 'w', encoding='utf-8') as f:
                    json.dump(config_data, f, indent=4, ensure_ascii=False)
                
                self.logger.info("تم تحديث الإعدادات")
                return jsonify({'status': 'updated', 'message': 'تم تحديث الإعدادات'})
                
            except Exception as e:
                return jsonify({'error': str(e)}), 500
    
    def setup_websocket_events(self):
        """إعداد أحداث WebSocket"""
        
        @self.socketio.on('connect')
        def handle_connect():
            """معالج اتصال عميل جديد"""
            self.system_data['connected_clients'] += 1
            self.logger.info(f"🔄 عميل متصل | العملاء: {self.system_data['connected_clients']}")
            
            # إرسال ترحيب
            emit('connected', {
                'message': 'مرحباً! تم الاتصال بنظام السيارة الذكية',
                'timestamp': datetime.now().isoformat(),
                'clients': self.system_data['connected_clients']
            })
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """معالج انفصال عميل"""
            self.system_data['connected_clients'] = max(0, self.system_data['connected_clients'] - 1)
            self.logger.info(f"🔄 عميل منفصل | العملاء: {self.system_data['connected_clients']}")
        
        @self.socketio.on('get_status')
        def handle_get_status():
            """معالج طلب حالة"""
            emit('system_update', self.get_current_status())
        
        @self.socketio.on('control_system')
        def handle_control_system(data):
            """معالج تحكم في النظام"""
            system = data.get('system')
            action = data.get('action')
            params = data.get('params', {})
            
            self.logger.info(f"🎮 تحكم: {system}.{action}({params})")
            
            # معالجة الأمر
            result = self.process_control_command(system, action, params)
            
            # إرسال النتيجة
            emit('control_result', {
                'system': system,
                'action': action,
                'result': result,
                'timestamp': datetime.now().isoformat()
            })
        
        @self.socketio.on('subscribe_logs')
        def handle_subscribe_logs():
            """معالج اشتراك في السجلات"""
            self.logger.info("📝 عميل مشترك في السجلات")
            # يمكن إضافة منطق إرسال السجلات الحية هنا
    
    def get_current_status(self):
        """الحصول على الحالة الحالية للنظام"""
        current_time = datetime.now()
        
        status = {
            'timestamp': current_time.isoformat(),
            'system': {
                'status': 'running',
                'cpu_temp': 45.6,
                'battery_voltage': 12.4,
                'uptime': int((current_time - datetime(2024, 1, 1)).total_seconds()),
                'connected_clients': self.system_data['connected_clients'],
                'memory_usage': 65.2,
                'disk_usage': 42.8
            },
            'can_bus': {
                'status': 'active',
                'status_class': 'active',
                'rpm': 1250,
                'speed': 65,
                'coolant_temp': 85,
                'fuel_level': 75,
                'throttle': 35,
                'last_update': current_time.isoformat()
            },
            'obd2': {
                'connected': True,
                'protocol': 'CAN',
                'supported_commands': 42,
                'trouble_codes': []
            },
            'camera': {
                'enabled': True,
                'active': False,
                'reverse_engaged': False,
                'status': 'ready'
            },
            'power': {
                'battery_voltage': 12.4,
                'acc_state': True,
                'system_status': 'running',
                'shutdown_pending': False
            },
            'cooling': {
                'cpu_temp': 45.6,
                'fan_speed': 40,
                'fan_running': True,
                'auto_mode': True
            },
            'audio': {
                'volume': 75,
                'muted': False,
                'source': 'system',
                'audio_level': -25.5
            }
        }
        
        return status
    
    def process_control_command(self, system, action, params):
        """معالجة أوامر التحكم"""
        commands = {
            'can_bus': {
                'start': lambda p: {'status': 'started', 'message': 'تم بدء CAN Bus'},
                'stop': lambda p: {'status': 'stopped', 'message': 'تم إيقاف CAN Bus'},
                'restart': lambda p: {'status': 'restarted', 'message': 'تم إعادة بدء CAN Bus'}
            },
            'obd2': {
                'scan': lambda p: {'status': 'scanned', 'message': 'تم مسح الأعطال'},
                'clear_codes': lambda p: {'status': 'cleared', 'message': 'تم مسح الرموز'}
            },
            'camera': {
                'start': lambda p: {'status': 'started', 'message': 'تم بدء الكاميرا'},
                'stop': lambda p: {'status': 'stopped', 'message': 'تم إيقاف الكاميرا'},
                'capture': lambda p: {'status': 'captured', 'message': 'تم التقاط صورة'}
            },
            'power': {
                'shutdown': lambda p: {'status': 'shutting_down', 'message': 'جاري الإيقاف'},
                'reboot': lambda p: {'status': 'rebooting', 'message': 'جاري إعادة التشغيل'}
            },
            'cooling': {
                'set_speed': lambda p: {'status': 'set', 'speed': p.get('speed', 50)},
                'auto_mode': lambda p: {'status': 'auto', 'enabled': p.get('enabled', True)}
            },
            'audio': {
                'set_volume': lambda p: {'status': 'set', 'volume': p.get('volume', 75)},
                'mute': lambda p: {'status': 'muted', 'muted': True},
                'unmute': lambda p: {'status': 'unmuted', 'muted': False}
            }
        }
        
        if system in commands and action in commands[system]:
            try:
                return commands[system][action](params)
            except Exception as e:
                return {'status': 'error', 'message': str(e)}
        else:
            return {'status': 'error', 'message': f'أمر غير معروف: {system}.{action}'}
    
    def broadcast_update(self):
        """بث تحديث للعملاء المتصلين"""
        if self.system_data['connected_clients'] > 0:
            status = self.get_current_status()
            self.socketio.emit('system_update', status)
            self.system_data['last_update'] = datetime.now()
    
    def broadcast_log(self, level, message, data=None):
        """بث سجل للعملاء المتصلين"""
        if self.system_data['connected_clients'] > 0:
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'level': level,
                'message': message,
                'data': data or {}
            }
            self.socketio.emit('log_entry', log_entry)
    
    def start_update_broadcast(self, interval=2):
        """بدء بث التحديثات الدورية"""
        def broadcast_loop():
            while self.running:
                try:
                    self.broadcast_update()
                    time.sleep(interval)
                except Exception as e:
                    self.logger.error(f"خطأ في بث التحديثات: {e}")
                    time.sleep(5)
        
        self.broadcast_thread = threading.Thread(target=broadcast_loop, daemon=True)
        self.broadcast_thread.start()
        self.logger.info(f"🎯 بدء بث التحديثات كل {interval} ثانية")
    
    def run(self):
        """تشغيل واجهة الويب"""
        self.logger.info(f"🌐 بدء واجهة الويب على {self.host}:{self.port}")
        
        self.running = True
        
        # بدء بث التحديثات
        self.start_update_broadcast()
        
        try:
            self.socketio.run(self.app, 
                            host=self.host, 
                            port=self.port,
                            debug=self.debug,
                            allow_unsafe_werkzeug=True)
        except KeyboardInterrupt:
            self.logger.info("إيقاف واجهة الويب")
        except Exception as e:
            self.logger.error(f"❌ خطأ في تشغيل واجهة الويب: {e}")
        finally:
            self.running = False
    
    def stop(self):
        """إيقاف واجهة الويب"""
        self.logger.info("إيقاف واجهة الويب")
        self.running = False

# تشغيل مباشر
if __name__ == "__main__":
    import logging
    
    # إعداد التسجيل
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("🌐 بدء واجهة الويب لنظام السيارة الذكية")
    print("========================================")
    
    # إنشاء وتشغيل الواجهة
    web_interface = CarWebInterface(port=5000, debug=True)
    
    try:
        web_interface.run()
    except KeyboardInterrupt:
        print("\nإيقاف واجهة الويب")
    except Exception as e:
        print(f"❌ خطأ: {e}")