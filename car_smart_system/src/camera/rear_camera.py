#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
نظام كاميرا الرجوع الذكية للسيارة
"""

import cv2
import numpy as np
import RPi.GPIO as GPIO
import logging
import threading
import time
from datetime import datetime
from pathlib import Path

class RearCameraSystem:
    """نظام كاميرا الرجوع الذكية"""
    
    def __init__(self, reverse_pin=22, camera_type='csi', resolution=(1920, 1080)):
        self.logger = logging.getLogger("Camera")
        self.REVERSE_PIN = reverse_pin
        self.CAMERA_TYPE = camera_type
        self.RESOLUTION = resolution
        self.running = False
        
        # إعدادات الكاميرا
        self.camera_config = {
            'show_guidelines': True,
            'night_vision': True,
            'motion_detection': False,
            'record_on_motion': False,
            'save_clips': True,
            'clip_duration': 30
        }
        
        # حالة النظام
        self.camera_state = {
            'active': False,
            'reverse_engaged': False,
            'night_mode': False,
            'recording': False,
            'last_activation': None,
            'frames_processed': 0
        }
        
        # إعداد GPIO
        self.setup_gpio()
        
        # إعداد الكاميرا
        self.setup_camera()
        
        # تحميل الإعدادات
        self.load_config()
    
    def setup_gpio(self):
        """إعداد دبابيس GPIO للكاميرا"""
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.REVERSE_PIN, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
            
            # إضافة مستشعر لحالة الريوس
            GPIO.add_event_detect(
                self.REVERSE_PIN,
                GPIO.BOTH,
                callback=self.reverse_state_changed,
                bouncetime=100
            )
            
            self.logger.info(f"✅ GPIO الكاميرا جاهز | Reverse Pin: {self.REVERSE_PIN}")
            
        except Exception as e:
            self.logger.error(f"❌ فشل إعداد GPIO: {e}")
            raise
    
    def setup_camera(self):
        """إعداد الكاميرا"""
        try:
            if self.CAMERA_TYPE == 'csi':
                # كاميرا CSI للرازبيري باي
                self.cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
            else:
                # كاميرا USB
                self.cap = cv2.VideoCapture(0)
            
            # إعداد دقة الكاميرا
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.RESOLUTION[0])
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.RESOLUTION[1])
            self.cap.set(cv2.CAP_PROP_FPS, 30)
            
            # التحقق من فتح الكاميرا
            if not self.cap.isOpened():
                raise Exception("لا يمكن فتح الكاميرا")
            
            self.logger.info(f"✅ الكاميرا جاهزة | النوع: {self.CAMERA_TYPE} | الدقة: {self.RESOLUTION}")
            
        except Exception as e:
            self.logger.error(f"❌ فشل إعداد الكاميرا: {e}")
            self.cap = None
    
    def load_config(self):
        """تحميل إعدادات الكاميرا"""
        try:
            config_file = Path('config/camera_config.json')
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    import json
                    config = json.load(f)
                    self.camera_config.update(config)
        except Exception as e:
            self.logger.warning(f"⚠️  لا يمكن تحميل إعدادات الكاميرا: {e}")
    
    def reverse_state_changed(self, channel):
        """تغير حالة سلك الريوس"""
        try:
            reverse_state = GPIO.input(channel)
            self.camera_state['reverse_engaged'] = bool(reverse_state)
            
            if reverse_state == GPIO.HIGH:
                self.logger.info("🚗 تفعيل كاميرا الرجوع")
                self.camera_state['active'] = True
                self.camera_state['last_activation'] = datetime.now()
                
                if not self.running:
                    # بدء عرض الكاميرا في خيط منفصل
                    camera_thread = threading.Thread(target=self.show_camera_feed)
                    camera_thread.daemon = True
                    camera_thread.start()
                
            else:
                self.logger.info("✅ إيقاف كاميرا الرجوع")
                self.camera_state['active'] = False
                
        except Exception as e:
            self.logger.error(f"خطأ في قراءة حالة الريوس: {e}")
    
    def show_camera_feed(self):
        """عرض فيديو الكاميرا"""
        if not self.cap:
            self.logger.error("الكاميرا غير متوفرة")
            return
        
        self.logger.info("🎬 بدء عرض فيديو الكاميرا...")
        
        # إنشاء نافذة كاملة الشاشة
        cv2.namedWindow('Rear Camera', cv2.WND_PROP_FULLSCREEN)
        cv2.setWindowProperty('Rear Camera', cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
        
        while self.camera_state['active'] and self.running:
            try:
                # قراءة الإطار
                ret, frame = self.cap.read()
                
                if not ret:
                    self.logger.error("خطأ في قراءة الإطار")
                    break
                
                # معالجة الإطار
                processed_frame = self.process_frame(frame)
                
                # عرض الإطار
                cv2.imshow('Rear Camera', processed_frame)
                self.camera_state['frames_processed'] += 1
                
                # الخروج عند الضغط على ESC
                key = cv2.waitKey(1) & 0xFF
                if key == 27:  # ESC
                    break
                    
            except Exception as e:
                self.logger.error(f"خطأ في عرض الكاميرا: {e}")
                break
        
        # تنظيف الموارد
        cv2.destroyAllWindows()
        self.logger.info("إيقاف عرض الكاميرا")
    
    def process_frame(self, frame):
        """معالجة إطار الفيديو"""
        try:
            # قلب الصورة لتبدو طبيعية
            frame = cv2.flip(frame, 1)
            
            # الحصول على أبعاد الصورة
            height, width = frame.shape[:2]
            
            # الرؤية الليلية
            if self.camera_config['night_vision'] and self.is_night_vision_needed(frame):
                frame = self.apply_night_vision(frame)
                self.camera_state['night_mode'] = True
            else:
                self.camera_state['night_mode'] = False
            
            # الخطوط الإرشادية
            if self.camera_config['show_guidelines']:
                frame = self.draw_guidelines(frame, width, height)
            
            # معلومات الإطار
            frame = self.add_overlay(frame, width, height)
            
            # كشف الحركة
            if self.camera_config['motion_detection']:
                motion_detected = self.detect_motion(frame)
                if motion_detected and self.camera_config['record_on_motion']:
                    self.start_recording()
            
            return frame
            
        except Exception as e:
            self.logger.error(f"خطأ في معالجة الإطار: {e}")
            return frame
    
    def is_night_vision_needed(self, frame):
        """فحص إذا كانت الرؤية الليلية مطلوبة"""
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            avg_brightness = np.mean(gray)
            return avg_brightness < 50  # إذا كانت الإضاءة منخفضة
        except:
            return False
    
    def apply_night_vision(self, frame):
        """تطبيق تأثير الرؤية الليلية"""
        try:
            # تحويل إلى تدرجات الرمادي
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # تحسين التباين
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)
            
            # تحويل إلى لون أخضر للرؤية الليلية
            night_vision = cv2.cvtColor(enhanced, cv2.COLOR_GRAY2BGR)
            night_vision[:, :, 0] = 0  # إزالة الأزرق
            night_vision[:, :, 2] = 0  # إزالة الأحمر
            
            return night_vision
            
        except Exception as e:
            self.logger.error(f"خطأ في تطبيق الرؤية الليلية: {e}")
            return frame
    
    def draw_guidelines(self, frame, width, height):
        """رسم الخطوط الإرشادية"""
        try:
            # الخطوط المركزية
            cv2.line(frame, (width // 2, 0), (width // 2, height), (0, 255, 0), 2)
            cv2.line(frame, (0, height // 2), (width, height // 2), (0, 255, 0), 2)
            
            # مناطق المسافة
            zones = [
                (int(height * 0.8), (0, 0, 255), "قريب جداً", 2),      # أحمر
                (int(height * 0.6), (0, 165, 255), "قريب", 2),         # برتقالي
                (int(height * 0.4), (0, 255, 255), "متوسط", 1),        # أصفر
                (int(height * 0.2), (0, 255, 0), "آمن", 1)             # أخضر
            ]
            
            for zone_y, zone_color, zone_text, thickness in zones:
                cv2.line(frame, (0, zone_y), (width, zone_y), zone_color, thickness)
                
                # إضافة نص المنطقة
                cv2.putText(frame, zone_text,
                          (width - 150, zone_y - 10),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.6, zone_color, 2)
            
            # خطوط مساعدة للركن
            cv2.rectangle(frame, (width // 4, height // 4),
                         (3 * width // 4, 3 * height // 4),
                         (255, 255, 0), 1)
            
            return frame
            
        except Exception as e:
            self.logger.error(f"خطأ في رسم الخطوط الإرشادية: {e}")
            return frame
    
    def add_overlay(self, frame, width, height):
        """إضافة معلومات على الفيديو"""
        try:
            # النص الرئيسي
            main_text = "كاميرا الرجوع للخلف"
            cv2.putText(frame, main_text,
                       (20, 40),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)
            
            # الوقت والتاريخ
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cv2.putText(frame, timestamp,
                       (width - 300, 40),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)
            
            # معلومات النظام
            if self.camera_state['night_mode']:
                mode_text = "الرؤية الليلية: مفعل"
                cv2.putText(frame, mode_text,
                          (20, height - 40),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # التعليمات
            instruction = "اضغط ESC للإغلاق"
            cv2.putText(frame, instruction,
                       (width - 250, height - 20),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 150, 150), 2)
            
            return frame
            
        except Exception as e:
            self.logger.error(f"خطأ في إضافة المعلومات: {e}")
            return frame
    
    def detect_motion(self, frame):
        """كشف الحركة في الإطار"""
        # تنفيذ بسيط لكشف الحركة
        # يمكن تطويره باستخدام خلفية متحركة
        return False
    
    def start_recording(self):
        """بدء تسجيل الفيديو"""
        if not self.camera_state['recording']:
            self.logger.info("🎥 بدء تسجيل الفيديو")
            self.camera_state['recording'] = True
            # يمكن إضافة منطق التسجيل هنا
    
    def save_frame(self, frame):
        """حفظ إطار كصورة"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"camera/capture_{timestamp}.jpg"
            
            cv2.imwrite(filename, frame)
            self.logger.debug(f"تم حفظ الإطار: {filename}")
            
        except Exception as e:
            self.logger.error(f"خطأ في حفظ الإطار: {e}")
    
    def start(self):
        """بدء نظام الكاميرا"""
        self.logger.info("📷 بدء نظام الكاميرا...")
        self.running = True
        
        try:
            while self.running:
                # مراقبة حالة الريوس
                reverse_state = GPIO.input(self.REVERSE_PIN)
                self.camera_state['reverse_engaged'] = bool(reverse_state)
                
                # إذا تم تفعيل الريوس ولكن الكاميرا غير نشطة
                if reverse_state == GPIO.HIGH and not self.camera_state['active']:
                    self.reverse_state_changed(self.REVERSE_PIN)
                
                time.sleep(0.1)  # تقليل استخدام CPU
                
        except KeyboardInterrupt:
            self.logger.info("إيقاف نظام الكاميرا")
        except Exception as e:
            self.logger.error(f"خطأ في نظام الكاميرا: {e}")
        finally:
            self.stop()
    
    def stop(self):
        """إيقاف نظام الكاميرا"""
        self.logger.info("إيقاف نظام الكاميرا")
        self.running = False
        self.camera_state['active'] = False
        
        if self.cap:
            self.cap.release()
        
        cv2.destroyAllWindows()
        GPIO.cleanup()
    
    @property
    def is_running(self):
        return self.running
    
    def get_camera_status(self):
        """الحصول على حالة الكاميرا"""
        return {
            'active': self.camera_state['active'],
            'reverse_engaged': self.camera_state['reverse_engaged'],
            'night_mode': self.camera_state['night_mode'],
            'recording': self.camera_state['recording'],
            'frames_processed': self.camera_state['frames_processed'],
            'last_activation': self.camera_state['last_activation']
        }

if __name__ == "__main__":
    # اختبار النظام
    import logging
    
    logging.basicConfig(level=logging.INFO)
    
    print("📷 اختبار نظام الكاميرا")
    print("توصيلات افتراضية:")
    print(f"  Reverse Pin: 22")
    print(f"  Camera Type: csi")
    print(f"  Resolution: 1920x1080")
    
    try:
        camera = RearCameraSystem()
        camera.start()
    except KeyboardInterrupt:
        print("\nإيقاف الاختبار")