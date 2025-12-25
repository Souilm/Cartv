#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
نظام معالجة الصوت الرقمي (DSP) للسيارة
"""

import pyaudio
import numpy as np
import logging
import threading
import json
import queue
import time
from pathlib import Path

class AudioSystem:
    """نظام معالجة الصوت DSP"""
    
    def __init__(self, output='hdmi', volume=80, eq_settings=None):
        self.logger = logging.getLogger("Audio")
        self.OUTPUT = output  # hdmi, jack, usb
        self.VOLUME = volume
        self.running = False
        
        # إعدادات DSP
        self.audio_config = {
            'sample_rate': 44100,
            'channels': 2,
            'chunk_size': 1024,
            'buffer_size': 4096,
            'output_device': None,
            'input_device': None
        }
        
        # إعدادات المعادل
        self.eq_settings = eq_settings or {
            'bass': {'freq': 100, 'gain': 0, 'q': 1.0},
            'mid': {'freq': 1000, 'gain': 0, 'q': 1.0},
            'treble': {'freq': 10000, 'gain': 0, 'q': 1.0}
        }
        
        # بيانات الصوت
        self.audio_data = {
            'volume': volume,
            'muted': False,
            'source': 'system',  # system, bluetooth, aux
            'equalizer_enabled': True,
            'surround_enabled': False,
            'fader_balance': {'front_rear': 0.0, 'left_right': 0.0},
            'processing_active': False,
            'audio_level': 0.0
        }
        
        # كائنات الصوت
        self.p = None
        self.stream = None
        self.audio_queue = queue.Queue()
        
        # إعداد النظام
        self.setup_audio()
        
        # تحميل الإعدادات
        self.load_config()
        
        # إنشاء الفلاتر
        self.setup_filters()
    
    def setup_audio(self):
        """إعداد نظام الصوت"""
        try:
            self.p = pyaudio.PyAudio()
            
            # البحث عن جهاز الإخراج المناسب
            device_index = self.find_output_device()
            if device_index is not None:
                self.audio_config['output_device'] = device_index
                self.logger.info(f"✅ جهاز الإخراج: {self.get_device_name(device_index)}")
            
            # البحث عن جهاز الإدخال المناسب
            input_index = self.find_input_device()
            if input_index is not None:
                self.audio_config['input_device'] = input_index
                self.logger.info(f"🎤 جهاز الإدخال: {self.get_device_name(input_index)}")
            
            self.logger.info(f"🔊 نظام الصوت جاهز | الإخراج: {self.OUTPUT}")
            
        except Exception as e:
            self.logger.error(f"❌ فشل إعداد الصوت: {e}")
            self.p = None
    
    def find_output_device(self):
        """البحث عن جهاز الإخراج المناسب"""
        try:
            for i in range(self.p.get_device_count()):
                device_info = self.p.get_device_info_by_index(i)
                
                # البحث حسب نوع الإخراج
                if self.OUTPUT == 'hdmi':
                    if 'hdmi' in device_info['name'].lower():
                        return i
                elif self.OUTPUT == 'jack':
                    if 'analog' in device_info['name'].lower() or 'headphones' in device_info['name'].lower():
                        return i
                elif self.OUTPUT == 'usb':
                    if 'usb' in device_info['name'].lower():
                        return i
            
            # استخدام الجهاز الافتراضي إذا لم يتم العثور
            default_output = self.p.get_default_output_device_info()
            return default_output['index']
            
        except Exception as e:
            self.logger.error(f"خطأ في البحث عن جهاز الإخراج: {e}")
            return None
    
    def find_input_device(self):
        """البحث عن جهاز الإدخال المناسب"""
        try:
            for i in range(self.p.get_device_count()):
                device_info = self.p.get_device_info_by_index(i)
                if device_info['maxInputChannels'] > 0:
                    return i
            return None
        except:
            return None
    
    def get_device_name(self, device_index):
        """الحصول على اسم الجهاز"""
        try:
            device_info = self.p.get_device_info_by_index(device_index)
            return device_info['name']
        except:
            return f"جهاز {device_index}"
    
    def load_config(self):
        """تحميل إعدادات الصوت"""
        try:
            config_file = Path('config/audio_config.json')
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.audio_config.update(config.get('audio_config', {}))
                    self.eq_settings.update(config.get('eq_settings', {}))
                    self.audio_data.update(config.get('audio_data', {}))
        except Exception as e:
            self.logger.warning(f"⚠️  لا يمكن تحميل إعدادات الصوت: {e}")
    
    def setup_filters(self):
        """إنشاء فلاتر المعادل"""
        try:
            # إنشاء فلاتر IIR للمعادل
            self.filters = {}
            
            for band, settings in self.eq_settings.items():
                if band in ['bass', 'mid', 'treble']:
                    self.filters[band] = self.create_peak_filter(
                        freq=settings['freq'],
                        gain=settings['gain'],
                        q=settings['q']
                    )
            
            self.logger.info("✅ فلاتر المعادل جاهزة")
            
        except Exception as e:
            self.logger.error(f"خطأ في إنشاء الفلاتر: {e}")
            self.filters = {}
    
    def create_peak_filter(self, freq, gain, q, sample_rate=44100):
        """إنشاء فلتر peak (معادل)"""
        try:
            A = 10 ** (gain / 40)
            w0 = 2 * np.pi * freq / sample_rate
            alpha = np.sin(w0) / (2 * q)
            
            b0 = 1 + alpha * A
            b1 = -2 * np.cos(w0)
            b2 = 1 - alpha * A
            a0 = 1 + alpha / A
            a1 = -2 * np.cos(w0)
            a2 = 1 - alpha / A
            
            return {
                'b': [b0/a0, b1/a0, b2/a0],
                'a': [1.0, a1/a0, a2/a0]
            }
            
        except Exception as e:
            self.logger.error(f"خطأ في إنشاء فلتر peak: {e}")
            return None
    
    def create_low_shelf(self, freq, gain, sample_rate=44100):
        """إنشاء فلتر low shelf (باس)"""
        try:
            A = 10 ** (gain / 40)
            w0 = 2 * np.pi * freq / sample_rate
            S = 1  # Shelf slope
            alpha = np.sin(w0) / 2 * np.sqrt((A + 1/A) * (1/S - 1) + 2)
            
            b0 = A * ((A+1) - (A-1)*np.cos(w0) + 2*np.sqrt(A)*alpha)
            b1 = 2*A * ((A-1) - (A+1)*np.cos(w0))
            b2 = A * ((A+1) - (A-1)*np.cos(w0) - 2*np.sqrt(A)*alpha)
            a0 = (A+1) + (A-1)*np.cos(w0) + 2*np.sqrt(A)*alpha
            a1 = -2 * ((A-1) + (A+1)*np.cos(w0))
            a2 = (A+1) + (A-1)*np.cos(w0) - 2*np.sqrt(A)*alpha
            
            return {
                'b': [b0/a0, b1/a0, b2/a0],
                'a': [1.0, a1/a0, a2/a0]
            }
            
        except Exception as e:
            self.logger.error(f"خطأ في إنشاء فلتر low shelf: {e}")
            return None
    
    def create_high_shelf(self, freq, gain, sample_rate=44100):
        """إنشاء فلتر high shelf (تربل)"""
        try:
            A = 10 ** (gain / 40)
            w0 = 2 * np.pi * freq / sample_rate
            S = 1  # Shelf slope
            alpha = np.sin(w0) / 2 * np.sqrt((A + 1/A) * (1/S - 1) + 2)
            
            b0 = A * ((A+1) + (A-1)*np.cos(w0) + 2*np.sqrt(A)*alpha)
            b1 = -2*A * ((A-1) + (A+1)*np.cos(w0))
            b2 = A * ((A+1) + (A-1)*np.cos(w0) - 2*np.sqrt(A)*alpha)
            a0 = (A+1) - (A-1)*np.cos(w0) + 2*np.sqrt(A)*alpha
            a1 = 2 * ((A-1) - (A+1)*np.cos(w0))
            a2 = (A+1) - (A-1)*np.cos(w0) - 2*np.sqrt(A)*alpha
            
            return {
                'b': [b0/a0, b1/a0, b2/a0],
                'a': [1.0, a1/a0, a2/a0]
            }
            
        except Exception as e:
            self.logger.error(f"خطأ في إنشاء فلتر high shelf: {e}")
            return None
    
    def apply_eq(self, audio_data):
        """تطبيق المعادل على البيانات الصوتية"""
        if not self.audio_data['equalizer_enabled'] or not self.filters:
            return audio_data
        
        try:
            processed = audio_data.copy()
            
            # تطبيق كل فلتر
            for band, filter_coeffs in self.filters.items():
                if filter_coeffs:
                    # تطبيق فلتر IIR
                    b = filter_coeffs['b']
                    a = filter_coeffs['a']
                    
                    # معالجة كل قناة
                    for channel in range(self.audio_config['channels']):
                        if channel < processed.shape[0]:
                            processed[channel] = self.apply_iir_filter(
                                processed[channel], b, a
                            )
            
            return processed
            
        except Exception as e:
            self.logger.error(f"خطأ في تطبيق المعادل: {e}")
            return audio_data
    
    def apply_iir_filter(self, data, b, a):
        """تطبيق فلتر IIR على إشارة"""
        try:
            # تنفيذ فلتر IIR
            y = np.zeros_like(data)
            
            for n in range(len(data)):
                # جزء البسط (feedforward)
                for k in range(min(len(b), n+1)):
                    y[n] += b[k] * data[n-k]
                
                # جزء المقام (feedback)
                for k in range(1, min(len(a), n+1)):
                    y[n] -= a[k] * y[n-k]
            
            return y
            
        except Exception as e:
            self.logger.error(f"خطأ في تطبيق فلتر IIR: {e}")
            return data
    
    def apply_volume(self, audio_data):
        """تطبيق مستوى الصوت"""
        try:
            if self.audio_data['muted']:
                return audio_data * 0
            
            volume_factor = self.audio_data['volume'] / 100.0
            return audio_data * volume_factor
            
        except Exception as e:
            self.logger.error(f"خطأ في تطبيق الصوت: {e}")
            return audio_data
    
    def apply_fader_balance(self, audio_data):
        """تطبيق موازنة الصوت (Fader/Balance)"""
        try:
            if self.audio_config['channels'] != 4:  # أمامية + خلفية
                return audio_data
            
            front_rear = self.audio_data['fader_balance']['front_rear']
            left_right = self.audio_data['fader_balance']['left_right']
            
            # حساب معاملات القنوات
            # القنوات: 0=أمام يسار, 1=أمام يمين, 2=خلف يسار, 3=خلف يمين
            front_gain = 1.0 - max(0, front_rear)
            rear_gain = 1.0 - max(0, -front_rear)
            
            left_gain = 1.0 - max(0, left_right)
            right_gain = 1.0 - max(0, -left_right)
            
            # تطبيق المعاملات
            gains = [
                front_gain * left_gain,   # أمام يسار
                front_gain * right_gain,  # أمام يمين
                rear_gain * left_gain,    # خلف يسار
                rear_gain * right_gain    # خلف يمين
            ]
            
            # تطبيق على كل قناة
            for i in range(min(len(gains), len(audio_data))):
                audio_data[i] *= gains[i]
            
            return audio_data
            
        except Exception as e:
            self.logger.error(f"خطأ في تطبيق الموازنة: {e}")
            return audio_data
    
    def calculate_audio_level(self, audio_data):
        """حساب مستوى الصوت"""
        try:
            if len(audio_data) > 0:
                # حساب RMS (الجذر التربيعي للمتوسط)
                rms = np.sqrt(np.mean(audio_data[0] ** 2))
                
                # تحويل إلى ديسيبل
                if rms > 0:
                    db = 20 * np.log10(rms)
                else:
                    db = -96  # صامت
                
                self.audio_data['audio_level'] = max(-96, min(0, db))
                
        except Exception as e:
            self.logger.debug(f"خطأ في حساب مستوى الصوت: {e}")
    
    def audio_processing_thread(self):
        """خيط معالجة الصوت"""
        self.logger.info("🎵 بدء معالجة الصوت...")
        
        try:
            # إنشاء تيار الصوت
            self.stream = self.p.open(
                format=pyaudio.paFloat32,
                channels=self.audio_config['channels'],
                rate=self.audio_config['sample_rate'],
                output=True,
                input=False,
                frames_per_buffer=self.audio_config['chunk_size'],
                output_device_index=self.audio_config['output_device']
            )
            
            self.audio_data['processing_active'] = True
            
            while self.running and self.audio_data['processing_active']:
                try:
                    # محاكاة بيانات صوتية (يمكن استبدالها بمدخل حقيقي)
                    # توليد نغمة اختبارية
                    t = np.linspace(0, 0.1, self.audio_config['chunk_size'])
                    test_signal = 0.5 * np.sin(2 * np.pi * 440 * t)  # نغمة 440 هرتز
                    
                    # تحويل إلى قنوات متعددة
                    audio_data = []
                    for i in range(self.audio_config['channels']):
                        audio_data.append(test_signal.copy())
                    
                    audio_array = np.array(audio_data, dtype=np.float32)
                    
                    # تطبيق المعالجات
                    audio_array = self.apply_eq(audio_array)
                    audio_array = self.apply_fader_balance(audio_array)
                    audio_array = self.apply_volume(audio_array)
                    
                    # حساب مستوى الصوت
                    self.calculate_audio_level(audio_array)
                    
                    # تحويل للشكل المطلوب للبث
                    audio_output = audio_array.T.flatten().astype(np.float32)
                    
                    # بث الصوت
                    self.stream.write(audio_output.tobytes())
                    
                    time.sleep(0.01)  # لمنع استخدام CPU عالي
                    
                except Exception as e:
                    self.logger.error(f"خطأ في معالجة الصوت: {e}")
                    break
            
        except Exception as e:
            self.logger.error(f"خطأ في خيط الصوت: {e}")
        finally:
            self.audio_data['processing_active'] = False
            if self.stream:
                self.stream.stop_stream()
                self.stream.close()
    
    def set_volume(self, volume):
        """ضبط مستوى الصوت"""
        try:
            volume = max(0, min(100, volume))
            self.audio_data['volume'] = volume
            self.logger.info(f"🔊 ضبط الصوت: {volume}%")
            return True
        except Exception as e:
            self.logger.error(f"خطأ في ضبط الصوت: {e}")
            return False
    
    def mute(self):
        """كتم الصوت"""
        self.audio_data['muted'] = True
        self.logger.info("🔇 كتم الصوت")
    
    def unmute(self):
        """إلغاء كتم الصوت"""
        self.audio_data['muted'] = False
        self.logger.info("🔊 إلغاء كتم الصوت")
    
    def set_eq_gain(self, band, gain):
        """ضبط كسب المعادل"""
        try:
            if band in self.eq_settings:
                self.eq_settings[band]['gain'] = gain
                self.setup_filters()  # إعادة إنشاء الفلاتر
                self.logger.info(f"🎛️  ضبط {band}: {gain}dB")
                return True
        except Exception as e:
            self.logger.error(f"خطأ في ضبط المعادل: {e}")
        return False
    
    def set_fader_balance(self, front_rear=0.0, left_right=0.0):
        """ضبط موازنة الصوت"""
        try:
            self.audio_data['fader_balance']['front_rear'] = max(-1.0, min(1.0, front_rear))
            self.audio_data['fader_balance']['left_right'] = max(-1.0, min(1.0, left_right))
            self.logger.info(f"⚖️  موازنة: أمام/خلف={front_rear:.1f}, يسار/يمين={left_right:.1f}")
            return True
        except Exception as e:
            self.logger.error(f"خطأ في ضبط الموازنة: {e}")
            return False
    
    def start(self):
        """بدء نظام الصوت"""
        self.logger.info("🔊 بدء نظام معالجة الصوت...")
        self.running = True
        
        # بدء خيط معالجة الصوت
        audio_thread = threading.Thread(target=self.audio_processing_thread)
        audio_thread.daemon = True
        audio_thread.start()
        
        try:
            while self.running:
                # مراقبة وحدة المعالجة
                time.sleep(1)
                
        except KeyboardInterrupt:
            self.logger.info("إيقاف نظام الصوت")
        except Exception as e:
            self.logger.error(f"خطأ في نظام الصوت: {e}")
        finally:
            self.stop()
    
    def stop(self):
        """إيقاف نظام الصوت"""
        self.logger.info("إيقاف نظام الصوت")
        self.running = False
        self.audio_data['processing_active'] = False
        
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        
        if self.p:
            self.p.terminate()
    
    @property
    def is_running(self):
        return self.running
    
    def get_audio_status(self):
        """الحصول على حالة الصوت"""
        return {
            'volume': self.audio_data['volume'],
            'muted': self.audio_data['muted'],
            'source': self.audio_data['source'],
            'equalizer_enabled': self.audio_data['equalizer_enabled'],
            'surround_enabled': self.audio_data['surround_enabled'],
            'fader_balance': self.audio_data['fader_balance'],
            'audio_level': self.audio_data['audio_level'],
            'processing_active': self.audio_data['processing_active']
        }

if __name__ == "__main__":
    # اختبار النظام
    import logging
    
    logging.basicConfig(level=logging.INFO)
    
    print("🔊 اختبار نظام الصوت")
    print("الإعدادات الافتراضية:")
    print(f"  Output: hdmi")
    print(f"  Volume: 80%")
    print(f"  Sample Rate: 44100Hz")
    
    try:
        audio = AudioSystem()
        audio.start()
    except KeyboardInterrupt:
        print("\nإيقاف الاختبار")