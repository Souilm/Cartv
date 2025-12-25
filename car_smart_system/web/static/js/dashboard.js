/**
 * 🚗 نظام لوحة تحكم السيارة الذكية
 * لوحة تحكم شاملة لأنظمة المراقبة والتحكم في السيارة
 * الإصدار: 2.0 | التاريخ: 2024
 */

// ============================================
// 1. تكوين النظام الأساسي
// ============================================
const CarDashboard = {
    // إعدادات النظام
    config: {
        apiEndpoints: {
            canBus: '/api/can-bus/status',
            obd2: '/api/obd2/live-data',
            power: '/api/power/status',
            camera: '/api/camera/status',
            cooling: '/api/cooling/temp',
            audio: '/api/audio/status',
            system: '/api/system/info'
        },
        refreshIntervals: {
            fast: 1000,      // تحديث سريع: كل ثانية
            normal: 3000,    // تحديث عادي: كل 3 ثواني
            slow: 10000      // تحديث بطيء: كل 10 ثواني
        },
        alerts: {
            highTemp: 85,    // درجة حرارة عالية خطيرة
            lowVoltage: 11.5, // جهد بطارية منخفض
            highRPM: 5000    // RPM عالي
        },
        soundEffects: true,
        animations: true
    },

    // حالة النظام الحالية
    state: {
        isConnected: false,
        lastUpdate: null,
        socket: null,
        dataCache: {},
        activeModules: {},
        charts: {},
        audioContext: null
    },

    // ============================================
    // 2. تهيئة النظام الرئيسية
    // ============================================
    init: function() {
        console.log('🚗 بدء تهيئة لوحة تحكم السيارة الذكية...');
        
        // تهيئة المكونات الأساسية
        this.initUI();
        this.initWebSocket();
        this.initCharts();
        this.initEventListeners();
        this.initAudioSystem();
        
        // بدء عمليات الخلفية
        this.startDataPolling();
        this.startSystemMonitor();
        
        // تحديث الواجهة
        this.updateUI();
        
        console.log('✅ لوحة التحكم جاهزة للتشغيل');
        this.showNotification('نظام السيارة الذكية جاهز', 'success');
    },

    // ============================================
    // 3. إدارة واجهة المستخدم
    // ============================================
    initUI: function() {
        // إنشاء هيكل HTML ديناميكي إذا لم يكن موجوداً
        if (!document.getElementById('dashboard-container')) {
            this.createDashboardStructure();
        }
        
        // تهيئة عناصر التحكم
        this.initControlPanels();
        this.initStatusIndicators();
        this.initAlertSystem();
    },

    createDashboardStructure: function() {
        const container = document.createElement('div');
        container.id = 'dashboard-container';
        container.className = 'car-dashboard';
        container.innerHTML = `
            <div class="dashboard-header">
                <h1><i class="fas fa-car"></i> نظام السيارة الذكية</h1>
                <div class="connection-status" id="connection-status">
                    <span class="status-dot"></span>
                    <span class="status-text">جاري التوصيل...</span>
                </div>
            </div>

            <div class="dashboard-grid">
                <!-- بطاقة بيانات السيارة -->
                <div class="dashboard-card main-card">
                    <div class="card-header">
                        <h3><i class="fas fa-tachometer-alt"></i> بيانات السيارة الحيوية</h3>
                        <span class="last-update" id="last-update">--:--:--</span>
                    </div>
                    <div class="card-body">
                        <div class="gauge-group">
                            <div class="gauge-container">
                                <div class="gauge" id="speed-gauge">
                                    <div class="gauge-label">السرعة</div>
                                    <div class="gauge-value" id="speed-value">0</div>
                                    <div class="gauge-unit">كم/س</div>
                                </div>
                            </div>
                            <div class="gauge-container">
                                <div class="gauge" id="rpm-gauge">
                                    <div class="gauge-label">دورة المحرك</div>
                                    <div class="gauge-value" id="rpm-value">0</div>
                                    <div class="gauge-unit">RPM</div>
                                </div>
                            </div>
                        </div>
                        
                        <div class="status-grid">
                            <div class="status-item">
                                <span class="status-icon"><i class="fas fa-thermometer-half"></i></span>
                                <span class="status-label">حرارة المحرك:</span>
                                <span class="status-value" id="engine-temp">--°C</span>
                            </div>
                            <div class="status-item">
                                <span class="status-icon"><i class="fas fa-battery-three-quarters"></i></span>
                                <span class="status-label">جهد البطارية:</span>
                                <span class="status-value" id="battery-voltage">--V</span>
                            </div>
                            <div class="status-item">
                                <span class="status-icon"><i class="fas fa-gas-pump"></i></span>
                                <span class="status-label">مستوى الوقود:</span>
                                <span class="status-value" id="fuel-level">--%</span>
                            </div>
                            <div class="status-item">
                                <span class="status-icon"><i class="fas fa-cogs"></i></span>
                                <span class="status-label">وضعية القير:</span>
                                <span class="status-value" id="gear-position">P</span>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- بطاقة نظام CAN Bus -->
                <div class="dashboard-card">
                    <div class="card-header">
                        <h3><i class="fas fa-network-wired"></i> نظام CAN Bus</h3>
                        <span class="badge" id="can-status">غير متصل</span>
                    </div>
                    <div class="card-body">
                        <div class="can-messages">
                            <div class="message-log" id="can-messages">
                                <div class="empty-state">جاري انتظار البيانات...</div>
                            </div>
                        </div>
                        <div class="can-controls">
                            <button class="btn btn-primary" onclick="CarDashboard.scanCANBus()">
                                <i class="fas fa-search"></i> مسح الشبكة
                            </button>
                            <button class="btn btn-secondary" onclick="CarDashboard.clearCANLog()">
                                <i class="fas fa-trash"></i> مسح السجلات
                            </button>
                        </div>
                    </div>
                </div>

                <!-- بطاقة OBD-II -->
                <div class="dashboard-card">
                    <div class="card-header">
                        <h3><i class="fas fa-plug"></i> نظام OBD-II</h3>
                        <span class="badge" id="obd-status">غير متصل</span>
                    </div>
                    <div class="card-body">
                        <div class="obd-info">
                            <div class="info-item">
                                <span>البروتوكول:</span>
                                <strong id="obd-protocol">--</strong>
                            </div>
                            <div class="info-item">
                                <span>الأوامر المدعومة:</span>
                                <strong id="obd-supported">0</strong>
                            </div>
                            <div class="info-item">
                                <span>رموز الأعطال:</span>
                                <strong id="obd-error-codes">0</strong>
                            </div>
                        </div>
                        <div class="obd-controls">
                            <button class="btn btn-success" onclick="CarDashboard.connectOBD()">
                                <i class="fas fa-link"></i> توصيل
                            </button>
                            <button class="btn btn-warning" onclick="CarDashboard.clearErrorCodes()">
                                <i class="fas fa-broom"></i> مسح الأعطال
                            </button>
                        </div>
                    </div>
                </div>

                <!-- بطاقة كاميرا الرجوع -->
                <div class="dashboard-card">
                    <div class="card-header">
                        <h3><i class="fas fa-camera"></i> كاميرا الرجوع</h3>
                        <div class="camera-status">
                            <span class="status-dot" id="camera-status-dot"></span>
                            <span id="camera-status-text">جاهزة</span>
                        </div>
                    </div>
                    <div class="card-body">
                        <div class="camera-preview" id="camera-preview">
                            <div class="preview-placeholder">
                                <i class="fas fa-camera"></i>
                                <p>معاينة الكاميرا</p>
                            </div>
                        </div>
                        <div class="camera-controls">
                            <button class="btn btn-info" onclick="CarDashboard.toggleCamera()">
                                <i class="fas fa-video"></i> تشغيل/إيقاف
                            </button>
                            <button class="btn btn-secondary" onclick="CarDashboard.cameraSettings()">
                                <i class="fas fa-cog"></i> إعدادات
                            </button>
                        </div>
                    </div>
                </div>

                <!-- بطاقة نظام الطاقة -->
                <div class="dashboard-card">
                    <div class="card-header">
                        <h3><i class="fas fa-bolt"></i> نظام الطاقة</h3>
                        <span class="badge" id="power-status">طبيعي</span>
                    </div>
                    <div class="card-body">
                        <div class="power-info">
                            <div class="power-gauge">
                                <div class="gauge-label">حالة البطارية</div>
                                <div class="battery-level" id="battery-level">
                                    <div class="battery-fill" style="width: 80%"></div>
                                </div>
                                <div class="power-readings">
                                    <div class="reading">
                                        <span>الجهد:</span>
                                        <strong id="power-voltage">12.4V</strong>
                                    </div>
                                    <div class="reading">
                                        <span>التيار:</span>
                                        <strong id="power-current">2.1A</strong>
                                    </div>
                                    <div class="reading">
                                        <span>الحرارة:</span>
                                        <strong id="power-temp">32°C</strong>
                                    </div>
                                </div>
                            </div>
                        </div>
                        <div class="power-controls">
                            <button class="btn btn-warning" onclick="CarDashboard.initiateShutdown()">
                                <i class="fas fa-power-off"></i> إغلاق آمن
                            </button>
                            <button class="btn btn-secondary" onclick="CarDashboard.togglePowerMode()">
                                <i class="fas fa-moon"></i> وضع التوفير
                            </button>
                        </div>
                    </div>
                </div>

                <!-- بطاقة نظام التبريد -->
                <div class="dashboard-card">
                    <div class="card-header">
                        <h3><i class="fas fa-fan"></i> نظام التبريد</h3>
                        <span class="badge" id="cooling-status">هادئ</span>
                    </div>
                    <div class="card-body">
                        <div class="cooling-info">
                            <div class="temp-readings">
                                <div class="temp-reading">
                                    <span>حرارة المعالج:</span>
                                    <strong id="cpu-temp">45°C</strong>
                                </div>
                                <div class="temp-reading">
                                    <span>سرعة المروحة:</span>
                                    <strong id="fan-speed">1200 RPM</strong>
                                </div>
                                <div class="temp-reading">
                                    <span>وضع التشغيل:</span>
                                    <strong id="fan-mode">ذكي</strong>
                                </div>
                            </div>
                            <div class="temp-chart-container">
                                <canvas id="temp-chart"></canvas>
                            </div>
                        </div>
                        <div class="cooling-controls">
                            <button class="btn btn-primary" onclick="CarDashboard.adjustFanSpeed('high')">
                                <i class="fas fa-tachometer-alt"></i> عالي
                            </button>
                            <button class="btn btn-secondary" onclick="CarDashboard.adjustFanSpeed('auto')">
                                <i class="fas fa-robot"></i> تلقائي
                            </button>
                            <button class="btn btn-secondary" onclick="CarDashboard.adjustFanSpeed('low')">
                                <i class="fas fa-volume-down"></i> منخفض
                            </button>
                        </div>
                    </div>
                </div>

                <!-- بطاقة نظام الصوت -->
                <div class="dashboard-card">
                    <div class="card-header">
                        <h3><i class="fas fa-volume-up"></i> نظام الصوت</h3>
                        <span class="badge" id="audio-status">نشط</span>
                    </div>
                    <div class="card-body">
                        <div class="audio-controls">
                            <div class="volume-control">
                                <span class="volume-label">الصوت العام</span>
                                <input type="range" min="0" max="100" value="70" 
                                       class="volume-slider" id="master-volume"
                                       onchange="CarDashboard.adjustVolume(this.value)">
                                <span class="volume-value" id="volume-value">70%</span>
                            </div>
                            
                            <div class="audio-presets">
                                <button class="btn btn-sm btn-outline" onclick="CarDashboard.setAudioPreset('normal')">
                                    عادي
                                </button>
                                <button class="btn btn-sm btn-outline" onclick="CarDashboard.setAudioPreset('bass')">
                                    باص قوي
                                </button>
                                <button class="btn btn-sm btn-outline" onclick="CarDashboard.setAudioPreset('vocal')">
                                    صوت واضح
                                </button>
                                <button class="btn btn-sm btn-outline" onclick="CarDashboard.setAudioPreset('surround')">
                                    محيطي
                                </button>
                            </div>
                            
                            <div class="audio-routing">
                                <h4>توجيه الصوت</h4>
                                <div class="routing-controls">
                                    <div class="fader-control">
                                        <span>أمامي/خلفي</span>
                                        <input type="range" min="0" max="100" value="50"
                                               class="fader-slider" id="fader-balance"
                                               onchange="CarDashboard.adjustFader(this.value)">
                                    </div>
                                    <div class="balance-control">
                                        <span>يسار/يمين</span>
                                        <input type="range" min="0" max="100" value="50"
                                               class="balance-slider" id="balance-control"
                                               onchange="CarDashboard.adjustBalance(this.value)">
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- بطاقة الرسوم البيانية -->
                <div class="dashboard-card full-width">
                    <div class="card-header">
                        <h3><i class="fas fa-chart-line"></i> التحليلات والرسوم البيانية</h3>
                        <div class="chart-controls">
                            <select id="chart-range" onchange="CarDashboard.updateChartRange(this.value)">
                                <option value="5m">5 دقائق</option>
                                <option value="15m">15 دقيقة</option>
                                <option value="30m" selected>30 دقيقة</option>
                                <option value="1h">ساعة</option>
                                <option value="3h">3 ساعات</option>
                            </select>
                        </div>
                    </div>
                    <div class="card-body">
                        <div class="charts-grid">
                            <div class="chart-container">
                                <canvas id="rpm-chart"></canvas>
                            </div>
                            <div class="chart-container">
                                <canvas id="speed-chart"></canvas>
                            </div>
                            <div class="chart-container">
                                <canvas id="temp-combined-chart"></canvas>
                            </div>
                            <div class="chart-container">
                                <canvas id="voltage-chart"></canvas>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- بطاقة السجلات -->
                <div class="dashboard-card">
                    <div class="card-header">
                        <h3><i class="fas fa-clipboard-list"></i> سجلات النظام</h3>
                        <button class="btn btn-sm btn-secondary" onclick="CarDashboard.clearLogs()">
                            مسح الكل
                        </button>
                    </div>
                    <div class="card-body">
                        <div class="log-container" id="system-logs">
                            <div class="log-entry">
                                <span class="log-time">10:30:15</span>
                                <span class="log-level info">INFO</span>
                                <span class="log-message">النظام جاهز للتشغيل</span>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- شريط الحالة السفلي -->
            <div class="dashboard-footer">
                <div class="footer-left">
                    <span class="system-info">
                        <i class="fas fa-microchip"></i>
                        <span id="cpu-usage">--%</span>
                        <i class="fas fa-memory"></i>
                        <span id="memory-usage">--%</span>
                        <i class="fas fa-hdd"></i>
                        <span id="disk-usage">--%</span>
                    </span>
                </div>
                <div class="footer-center">
                    <span id="system-time">--:--:--</span>
                </div>
                <div class="footer-right">
                    <span class="data-rate">
                        <i class="fas fa-exchange-alt"></i>
                        <span id="data-rate">0/0 رسالة</span>
                    </span>
                    <span class="uptime">
                        <i class="fas fa-clock"></i>
                        <span id="system-uptime">00:00:00</span>
                    </span>
                </div>
            </div>

            <!-- نظام الإشعارات -->
            <div class="notifications-container" id="notifications-container"></div>

            <!-- نافذة الإعدادات -->
            <div class="settings-modal" id="settings-modal">
                <div class="modal-content">
                    <div class="modal-header">
                        <h3><i class="fas fa-cog"></i> إعدادات النظام</h3>
                        <button class="close-btn" onclick="CarDashboard.hideSettings()">&times;</button>
                    </div>
                    <div class="modal-body">
                        <div class="settings-section">
                            <h4>إعدادات التحديث</h4>
                            <div class="setting-item">
                                <label>سرعة التحديث:</label>
                                <select id="refresh-speed">
                                    <option value="1000">سريع (1 ثانية)</option>
                                    <option value="3000" selected>عادي (3 ثواني)</option>
                                    <option value="5000">بطيء (5 ثواني)</option>
                                </select>
                            </div>
                            <div class="setting-item">
                                <label>
                                    <input type="checkbox" id="auto-refresh" checked>
                                    تحديث تلقائي
                                </label>
                            </div>
                        </div>
                        
                        <div class="settings-section">
                            <h4>الإشعارات والأصوات</h4>
                            <div class="setting-item">
                                <label>
                                    <input type="checkbox" id="enable-sounds" checked>
                                    تشغيل الأصوات
                                </label>
                            </div>
                            <div class="setting-item">
                                <label>
                                    <input type="checkbox" id="enable-notifications" checked>
                                    إظهار الإشعارات
                                </label>
                            </div>
                            <div class="setting-item">
                                <label>نبرة التنبيه:</label>
                                <select id="alert-tone">
                                    <option value="beep">نبضة</option>
                                    <option value="chime">جرس</option>
                                    <option value="buzzer">صرير</option>
                                </select>
                            </div>
                        </div>
                        
                        <div class="settings-section">
                            <h4>مظهر الواجهة</h4>
                            <div class="setting-item">
                                <label>السمة:</label>
                                <select id="theme-selector">
                                    <option value="dark">داكن</option>
                                    <option value="light">فاتح</option>
                                    <option value="auto">تلقائي</option>
                                </select>
                            </div>
                            <div class="setting-item">
                                <label>
                                    <input type="checkbox" id="enable-animations" checked>
                                    تمكين الحركات
                                </label>
                            </div>
                        </div>
                    </div>
                    <div class="modal-footer">
                        <button class="btn btn-primary" onclick="CarDashboard.saveSettings()">
                            حفظ الإعدادات
                        </button>
                        <button class="btn btn-secondary" onclick="CarDashboard.hideSettings()">
                            إلغاء
                        </button>
                    </div>
                </div>
            </div>
        `;
        
        document.body.appendChild(container);
        
        // إضافة أنماط CSS الأساسية
        this.injectBaseStyles();
    },

    // ============================================
    // 4. إدارة البيانات والاتصالات
    // ============================================
    initWebSocket: function() {
        const wsUrl = `ws://${window.location.host}/ws`;
        
        try {
            this.state.socket = new WebSocket(wsUrl);
            
            this.state.socket.onopen = () => {
                console.log('✅ متصل بالخادم عبر WebSocket');
                this.state.isConnected = true;
                this.updateConnectionStatus(true);
                this.showNotification('متصل بالخادم بنجاح', 'success');
                
                // طلب البيانات الأولية
                this.requestInitialData();
            };
            
            this.state.socket.onmessage = (event) => {
                this.handleWebSocketMessage(event.data);
            };
            
            this.state.socket.onclose = () => {
                console.log('❌ انقطع الاتصال بالخادم');
                this.state.isConnected = false;
                this.updateConnectionStatus(false);
                this.showNotification('انقطع الاتصال بالخادم', 'warning');
                
                // محاولة إعادة الاتصال بعد 5 ثواني
                setTimeout(() => {
                    this.initWebSocket();
                }, 5000);
            };
            
            this.state.socket.onerror = (error) => {
                console.error('❌ خطأ في WebSocket:', error);
                this.showNotification('خطأ في الاتصال', 'error');
            };
            
        } catch (error) {
            console.error('❌ فشل إنشاء اتصال WebSocket:', error);
            this.showNotification('فشل الاتصال بالخادم', 'error');
            
            // استخدام AJAX كبديل
            this.startAJAXPolling();
        }
    },

    handleWebSocketMessage: function(data) {
        try {
            const message = JSON.parse(data);
            this.state.lastUpdate = new Date();
            
            switch (message.type) {
                case 'system_status':
                    this.handleSystemStatus(message.data);
                    break;
                    
                case 'can_data':
                    this.handleCANData(message.data);
                    break;
                    
                case 'obd_data':
                    this.handleOBDData(message.data);
                    break;
                    
                case 'camera_status':
                    this.handleCameraStatus(message.data);
                    break;
                    
                case 'power_status':
                    this.handlePowerStatus(message.data);
                    break;
                    
                case 'cooling_status':
                    this.handleCoolingStatus(message.data);
                    break;
                    
                case 'audio_status':
                    this.handleAudioStatus(message.data);
                    break;
                    
                case 'log_entry':
                    this.addLogEntry(message.data);
                    break;
                    
                case 'alert':
                    this.handleAlert(message.data);
                    break;
                    
                default:
                    console.log('📨 رسالة غير معروفة:', message);
            }
            
            // تحديث مؤشر آخر تحديث
            this.updateLastUpdateTime();
            
        } catch (error) {
            console.error('❌ خطأ في معالجة الرسالة:', error);
        }
    },

    requestInitialData: function() {
        const requests = [
            { type: 'request', data: { command: 'get_system_status' } },
            { type: 'request', data: { command: 'get_can_data' } },
            { type: 'request', data: { command: 'get_obd_data' } },
            { type: 'request', data: { command: 'get_power_status' } },
            { type: 'request', data: { command: 'get_cooling_status' } }
        ];
        
        requests.forEach(request => {
            if (this.state.socket && this.state.socket.readyState === WebSocket.OPEN) {
                this.state.socket.send(JSON.stringify(request));
            }
        });
    },

    sendCommand: function(command, data = {}) {
        if (this.state.isConnected && this.state.socket) {
            const message = {
                type: 'command',
                command: command,
                data: data,
                timestamp: new Date().toISOString()
            };
            
            this.state.socket.send(JSON.stringify(message));
            
            // تسجيل الأمر في السجلات
            this.addLogEntry({
                level: 'info',
                message: `تم إرسال أمر: ${command}`,
                source: 'Dashboard'
            });
            
            return true;
        } else {
            console.warn('⚠️  لا يمكن إرسال الأمر - غير متصل');
            this.showNotification('غير متصل بالخادم', 'warning');
            return false;
        }
    },

    // ============================================
    // 5. معالجة البيانات الخاصة بكل نظام
    // ============================================
    handleSystemStatus: function(data) {
        this.state.dataCache.system = data;
        
        // تحديث معلومات النظام
        if (document.getElementById('cpu-usage') && data.cpu_usage !== undefined) {
            document.getElementById('cpu-usage').textContent = `${data.cpu_usage}%`;
        }
        
        if (document.getElementById('memory-usage') && data.memory_usage !== undefined) {
            document.getElementById('memory-usage').textContent = `${data.memory_usage}%`;
        }
        
        if (document.getElementById('disk-usage') && data.disk_usage !== undefined) {
            document.getElementById('disk-usage').textContent = `${data.disk_usage}%`;
        }
        
        if (document.getElementById('system-uptime') && data.uptime !== undefined) {
            document.getElementById('system-uptime').textContent = this.formatUptime(data.uptime);
        }
    },

    handleCANData: function(data) {
        this.state.dataCache.can = data;
        
        // تحديث حالة CAN Bus
        if (document.getElementById('can-status')) {
            const statusElement = document.getElementById('can-status');
            statusElement.textContent = data.connected ? 'متصل' : 'غير متصل';
            statusElement.className = `badge ${data.connected ? 'connected' : 'disconnected'}`;
        }
        
        // تحديث قيم البيانات
        if (data.rpm !== undefined) {
            this.updateGauge('rpm-value', data.rpm);
            this.updateChartData('rpm-chart', data.rpm);
        }
        
        if (data.speed !== undefined) {
            this.updateGauge('speed-value', data.speed);
            this.updateChartData('speed-chart', data.speed);
        }
        
        if (data.coolant_temp !== undefined) {
            document.getElementById('engine-temp').textContent = `${data.coolant_temp}°C`;
            this.updateChartData('temp-combined-chart', data.coolant_temp, 1);
        }
        
        if (data.gear_position !== undefined) {
            document.getElementById('gear-position').textContent = data.gear_position;
        }
        
        if (data.fuel_level !== undefined) {
            document.getElementById('fuel-level').textContent = `${data.fuel_level}%`;
        }
        
        // إضافة رسائل جديدة للسجل
        if (data.messages && Array.isArray(data.messages)) {
            this.updateCANMessages(data.messages);
        }
        
        // التحقق من الإنذارات
        this.checkCANAlerts(data);
    },

    handleOBDData: function(data) {
        this.state.dataCache.obd = data;
        
        // تحديث حالة OBD-II
        if (document.getElementById('obd-status')) {
            const statusElement = document.getElementById('obd-status');
            statusElement.textContent = data.connected ? 'متصل' : 'غير متصل';
            statusElement.className = `badge ${data.connected ? 'connected' : 'disconnected'}`;
        }
        
        // تحديث معلومات OBD
        if (data.protocol !== undefined) {
            document.getElementById('obd-protocol').textContent = data.protocol;
        }
        
        if (data.supported_commands !== undefined) {
            document.getElementById('obd-supported').textContent = data.supported_commands;
        }
        
        if (data.error_codes !== undefined) {
            const errorCount = Array.isArray(data.error_codes) ? data.error_codes.length : 0;
            document.getElementById('obd-error-codes').textContent = errorCount;
            
            if (errorCount > 0) {
                this.showNotification(`تم اكتشاف ${errorCount} رمز عطل`, 'warning');
            }
        }
        
        // تحديث بيانات البطارية
        if (data.voltage !== undefined) {
            document.getElementById('battery-voltage').textContent = `${data.voltage.toFixed(1)}V`;
            this.updateChartData('voltage-chart', data.voltage);
            
            // تحديث مستوى البطارية
            this.updateBatteryLevel(data.voltage);
        }
    },

    handleCameraStatus: function(data) {
        this.state.dataCache.camera = data;
        
        // تحديث حالة الكاميرا
        if (document.getElementById('camera-status-text')) {
            document.getElementById('camera-status-text').textContent = 
                data.active ? 'نشطة' : 'متوقفة';
        }
        
        if (document.getElementById('camera-status-dot')) {
            document.getElementById('camera-status-dot').className = 
                `status-dot ${data.active ? 'active' : 'inactive'}`;
        }
        
        // تحديث معاينة الكاميرا
        if (data.active && data.frame_url) {
            this.updateCameraPreview(data.frame_url);
        }
    },

    handlePowerStatus: function(data) {
        this.state.dataCache.power = data;
        
        // تحديث حالة الطاقة
        if (document.getElementById('power-status')) {
            const statusElement = document.getElementById('power-status');
            let statusText = 'طبيعي';
            let statusClass = 'normal';
            
            if (data.voltage < this.config.alerts.lowVoltage) {
                statusText = 'منخفض';
                statusClass = 'warning';
            } else if (data.temperature > 50) {
                statusText = 'ساخن';
                statusClass = 'danger';
            }
            
            statusElement.textContent = statusText;
            statusElement.className = `badge ${statusClass}`;
        }
        
        // تحديث قراءات الطاقة
        if (data.voltage !== undefined) {
            document.getElementById('power-voltage').textContent = `${data.voltage.toFixed(1)}V`;
        }
        
        if (data.current !== undefined) {
            document.getElementById('power-current').textContent = `${data.current.toFixed(2)}A`;
        }
        
        if (data.temperature !== undefined) {
            document.getElementById('power-temp').textContent = `${data.temperature}°C`;
        }
        
        // تحديث مستوى البطارية
        if (data.battery_level !== undefined) {
            this.updateBatteryUI(data.battery_level);
        }
    },

    handleCoolingStatus: function(data) {
        this.state.dataCache.cooling = data;
        
        // تحديث حالة التبريد
        if (document.getElementById('cooling-status')) {
            const statusElement = document.getElementById('cooling-status');
            let statusText = 'هادئ';
            let statusClass = 'normal';
            
            if (data.cpu_temp > 70) {
                statusText = 'ساخن';
                statusClass = 'warning';
            } else if (data.cpu_temp > 80) {
                statusText = 'حرج';
                statusClass = 'danger';
            }
            
            statusElement.textContent = statusText;
            statusElement.className = `badge ${statusClass}`;
        }
        
        // تحديث قراءات التبريد
        if (data.cpu_temp !== undefined) {
            document.getElementById('cpu-temp').textContent = `${data.cpu_temp}°C`;
            this.updateChartData('temp-combined-chart', data.cpu_temp, 0);
        }
        
        if (data.fan_speed !== undefined) {
            document.getElementById('fan-speed').textContent = `${data.fan_speed} RPM`;
        }
        
        if (data.mode !== undefined) {
            document.getElementById('fan-mode').textContent = 
                data.mode === 'auto' ? 'ذكي' : 
                data.mode === 'high' ? 'عالي' : 'منخفض';
        }
    },

    handleAudioStatus: function(data) {
        this.state.dataCache.audio = data;
        
        // تحديث حالة الصوت
        if (document.getElementById('audio-status')) {
            document.getElementById('audio-status').textContent = 
                data.active ? 'نشط' : 'صامت';
        }
        
        // تحديث عناصر التحكم بالصوت
        if (data.volume !== undefined) {
            const volumeSlider = document.getElementById('master-volume');
            const volumeValue = document.getElementById('volume-value');
            
            if (volumeSlider) volumeSlider.value = data.volume;
            if (volumeValue) volumeValue.textContent = `${data.volume}%`;
        }
        
        if (data.preset !== undefined) {
            this.highlightAudioPreset(data.preset);
        }
    },

    handleAlert: function(alertData) {
        console.log('🚨 إنذار:', alertData);
        
        // عرض الإشعار
        this.showNotification(alertData.message, alertData.level);
        
        // تشغيل صوت التنبيه
        if (this.config.soundEffects && alertData.level === 'warning' || alertData.level === 'error') {
            this.playAlertSound(alertData.level);
        }
        
        // إضافة للسجلات
        this.addLogEntry({
            level: alertData.level,
            message: alertData.message,
            source: alertData.source || 'System'
        });
    },

    // ============================================
    // 6. وظائف التحكم
    // ============================================
    scanCANBus: function() {
        this.sendCommand('scan_can_bus');
        this.showNotification('جاري مسح شبكة CAN Bus...', 'info');
    },

    clearCANLog: function() {
        const messagesContainer = document.getElementById('can-messages');
        if (messagesContainer) {
            messagesContainer.innerHTML = '<div class="empty-state">جاري انتظار البيانات...</div>';
        }
        
        this.addLogEntry({
            level: 'info',
            message: 'تم مسح سجلات CAN Bus',
            source: 'Dashboard'
        });
    },

    connectOBD: function() {
        this.sendCommand('connect_obd');
        this.showNotification('جاري الاتصال بنظام OBD-II...', 'info');
    },

    clearErrorCodes: function() {
        if (confirm('هل تريد مسح جميع رموز الأعطال؟')) {
            this.sendCommand('clear_error_codes');
            this.showNotification('جاري مسح رموز الأعطال...', 'info');
        }
    },

    toggleCamera: function() {
        this.sendCommand('toggle_camera');
        
        // تحديث الواجهة فوراً
        const cameraData = this.state.dataCache.camera;
        if (cameraData) {
            cameraData.active = !cameraData.active;
            this.handleCameraStatus(cameraData);
        }
    },

    initiateShutdown: function() {
        if (confirm('هل تريد إيقاف النظام بشكل آمن؟ سيتم حفظ جميع البيانات قبل الإغلاق.')) {
            this.sendCommand('safe_shutdown');
            this.showNotification('جاري إيقاف النظام بشكل آمن...', 'warning');
            
            // عرض عداد تنازلي
            this.showShutdownCountdown(30);
        }
    },

    adjustFanSpeed: function(speed) {
        this.sendCommand('set_fan_speed', { speed: speed });
        
        let speedText = '';
        switch(speed) {
            case 'high': speedText = 'عالية'; break;
            case 'low': speedText = 'منخفضة'; break;
            default: speedText = 'تلقائية';
        }
        
        this.showNotification(`تم ضبط سرعة المروحة على ${speedText}`, 'info');
    },

    adjustVolume: function(volume) {
        this.sendCommand('set_volume', { volume: parseInt(volume) });
        document.getElementById('volume-value').textContent = `${volume}%`;
    },

    setAudioPreset: function(preset) {
        this.sendCommand('set_audio_preset', { preset: preset });
        this.highlightAudioPreset(preset);
        
        const presetNames = {
            'normal': 'عادي',
            'bass': 'باص قوي',
            'vocal': 'صوت واضح',
            'surround': 'محيطي'
        };
        
        this.showNotification(`تم تطبيق إعداد الصوت: ${presetNames[preset] || preset}`, 'info');
    },

    adjustFader: function(value) {
        this.sendCommand('set_fader', { value: parseInt(value) });
    },

    adjustBalance: function(value) {
        this.sendCommand('set_balance', { value: parseInt(value) });
    },

    // ============================================
    // 7. الرسوم البيانية
    // ============================================
    initCharts: function() {
        // مخطط RPM
        const rpmCtx = document.getElementById('rpm-chart');
        if (rpmCtx) {
            this.state.charts.rpm = this.createLineChart(rpmCtx, {
                label: 'RPM',
                color: 'rgb(52, 152, 219)',
                min: 0,
                max: 8000
            });
        }
        
        // مخطط السرعة
        const speedCtx = document.getElementById('speed-chart');
        if (speedCtx) {
            this.state.charts.speed = this.createLineChart(speedCtx, {
                label: 'السرعة',
                color: 'rgb(46, 204, 113)',
                min: 0,
                max: 200
            });
        }
        
        // مخطط الحرارة المدمج
        const tempCtx = document.getElementById('temp-combined-chart');
        if (tempCtx) {
            this.state.charts.temperature = new Chart(tempCtx, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [
                        {
                            label: 'حرارة المعالج',
                            data: [],
                            borderColor: 'rgb(231, 76, 60)',
                            backgroundColor: 'rgba(231, 76, 60, 0.1)',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.4
                        },
                        {
                            label: 'حرارة المحرك',
                            data: [],
                            borderColor: 'rgb(243, 156, 18)',
                            backgroundColor: 'rgba(243, 156, 18, 0.1)',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.4
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            labels: {
                                color: '#ffffff'
                            }
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 120,
                            grid: {
                                color: 'rgba(255, 255, 255, 0.1)'
                            },
                            ticks: {
                                color: '#aaaaaa'
                            }
                        },
                        x: {
                            grid: {
                                color: 'rgba(255, 255, 255, 0.1)'
                            },
                            ticks: {
                                color: '#aaaaaa'
                            }
                        }
                    }
                }
            });
        }
        
        // مخطط الجهد
        const voltageCtx = document.getElementById('voltage-chart');
        if (voltageCtx) {
            this.state.charts.voltage = this.createLineChart(voltageCtx, {
                label: 'الجهد',
                color: 'rgb(155, 89, 182)',
                min: 10,
                max: 15,
                unit: 'V'
            });
        }
    },

    createLineChart: function(ctx, config) {
        return new Chart(ctx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: config.label,
                    data: [],
                    borderColor: config.color,
                    backgroundColor: config.color.replace('rgb', 'rgba').replace(')', ', 0.1)'),
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: config.min === 0,
                        min: config.min,
                        max: config.max,
                        grid: {
                            color: 'rgba(255, 255, 255, 0.1)'
                        },
                        ticks: {
                            color: '#aaaaaa',
                            callback: function(value) {
                                return config.unit ? value + config.unit : value;
                            }
                        }
                    },
                    x: {
                        grid: {
                            color: 'rgba(255, 255, 255, 0.1)'
                        },
                        ticks: {
                            color: '#aaaaaa',
                            maxTicksLimit: 10
                        }
                    }
                }
            }
        });
    },

    updateChartData: function(chartId, value, datasetIndex = 0) {
        const chart = this.state.charts[chartId];
        if (!chart) return;
        
        const now = new Date();
        const timeLabel = now.toLocaleTimeString('ar-SA', {
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit'
        });
        
        // إضافة البيانات
        if (chart.data.labels.length > 30) { // حفظ آخر 30 نقطة
            chart.data.labels.shift();
            chart.data.datasets.forEach(dataset => {
                if (dataset.data.length > 30) {
                    dataset.data.shift();
                }
            });
        }
        
        chart.data.labels.push(timeLabel);
        
        if (chart.data.datasets[datasetIndex]) {
            chart.data.datasets[datasetIndex].data.push(value);
        }
        
        // موازنة مجموعات البيانات الأخرى
        chart.data.datasets.forEach((dataset, index) => {
            if (index !== datasetIndex && dataset.data.length < chart.data.labels.length) {
                const lastValue = dataset.data.length > 0 ? dataset.data[dataset.data.length - 1] : 0;
                dataset.data.push(lastValue);
            }
        });
        
        chart.update('none');
    },

    // ============================================
    // 8. مساعدات ووظائف خدمية
    // ============================================
    updateGauge: function(elementId, value) {
        const element = document.getElementById(elementId);
        if (element) {
            // تحريك القيمة
            element.classList.remove('value-changing');
            void element.offsetWidth; // إعادة التدفق
            element.classList.add('value-changing');
            
            // تحديث القيمة
            element.textContent = Math.round(value);
            
            // إزالة التحريك بعد فترة
            setTimeout(() => {
                element.classList.remove('value-changing');
            }, 500);
        }
    },

    updateCANMessages: function(messages) {
        const container = document.getElementById('can-messages');
        if (!container) return;
        
        // إزالة حالة الانتظار
        const emptyState = container.querySelector('.empty-state');
        if (emptyState) emptyState.remove();
        
        // إضافة الرسائل الجديدة
        messages.slice(-5).reverse().forEach(msg => { // آخر 5 رسائل
            const messageElement = document.createElement('div');
            messageElement.className = 'can-message';
            
            const time = new Date(msg.timestamp).toLocaleTimeString('ar-SA');
            const idHex = msg.id.toString(16).toUpperCase().padStart(3, '0');
            
            messageElement.innerHTML = `
                <span class="message-time">${time}</span>
                <span class="message-id">0x${idHex}</span>
                <span class="message-data">${msg.data.map(b => b.toString(16).padStart(2, '0').toUpperCase()).join(' ')}</span>
                <span class="message-desc">${msg.description || ''}</span>
            `;
            
            container.insertBefore(messageElement, container.firstChild);
        });
        
        // الحفاظ على الحد الأقصى للرسائل
        while (container.children.length > 20) {
            container.removeChild(container.lastChild);
        }
    },

    updateCameraPreview: function(frameUrl) {
        const preview = document.getElementById('camera-preview');
        if (!preview) return;
        
        // إزالة العنصر النائب
        const placeholder = preview.querySelector('.preview-placeholder');
        if (placeholder) placeholder.style.display = 'none';
        
        // إنشاء أو تحديث عنصر الصورة
        let img = preview.querySelector('img');
        if (!img) {
            img = document.createElement('img');
            img.className = 'camera-feed';
            preview.appendChild(img);
        }
        
        // تحديث مصدر الصورة
        img.src = `${frameUrl}?t=${new Date().getTime()}`;
        img.alt = 'معاينة كاميرا الرجوع';
    },

    updateBatteryUI: function(level) {
        const batteryFill = document.querySelector('.battery-fill');
        if (!batteryFill) return;
        
        // تحديث العرض
        batteryFill.style.width = `${level}%`;
        
        // تحديث اللون بناءً على المستوى
        if (level > 60) {
            batteryFill.style.backgroundColor = '#2ecc71';
        } else if (level > 30) {
            batteryFill.style.backgroundColor = '#f39c12';
        } else {
            batteryFill.style.backgroundColor = '#e74c3c';
        }
    },

    updateBatteryLevel: function(voltage) {
        // حساب مستوى البطارية من الجهد (تقريبي)
        let level = 0;
        
        if (voltage >= 12.7) level = 100;
        else if (voltage >= 12.5) level = 75;
        else if (voltage >= 12.3) level = 50;
        else if (voltage >= 12.1) level = 25;
        else if (voltage >= 11.9) level = 10;
        else level = 5;
        
        this.updateBatteryUI(level);
    },

    updateConnectionStatus: function(connected) {
        const statusElement = document.getElementById('connection-status');
        if (statusElement) {
            const dot = statusElement.querySelector('.status-dot');
            const text = statusElement.querySelector('.status-text');
            
            if (connected) {
                statusElement.className = 'connection-status connected';
                dot.className = 'status-dot active';
                text.textContent = 'متصل بالخادم';
            } else {
                statusElement.className = 'connection-status disconnected';
                dot.className = 'status-dot inactive';
                text.textContent = 'غير متصل';
            }
        }
    },

    updateLastUpdateTime: function() {
        if (!this.state.lastUpdate) return;
        
        const element = document.getElementById('last-update');
        if (element) {
            const time = this.state.lastUpdate.toLocaleTimeString('ar-SA');
            element.textContent = time;
        }
    },

    // ============================================
    // 9. نظام الإشعارات والسجلات
    // ============================================
    showNotification: function(message, level = 'info') {
        const container = document.getElementById('notifications-container');
        if (!container) return;
        
        const notification = document.createElement('div');
        notification.className = `notification notification-${level}`;
        
        const icons = {
            'info': 'fas fa-info-circle',
            'success': 'fas fa-check-circle',
            'warning': 'fas fa-exclamation-triangle',
            'error': 'fas fa-times-circle'
        };
        
        notification.innerHTML = `
            <div class="notification-icon">
                <i class="${icons[level] || icons.info}"></i>
            </div>
            <div class="notification-content">
                <div class="notification-message">${message}</div>
                <div class="notification-time">${new Date().toLocaleTimeString('ar-SA')}</div>
            </div>
            <button class="notification-close" onclick="this.parentElement.remove()">
                <i class="fas fa-times"></i>
            </button>
        `;
        
        container.appendChild(notification);
        
        // إزالة تلقائية بعد 5 ثوان
        setTimeout(() => {
            if (notification.parentNode) {
                notification.classList.add('fade-out');
                setTimeout(() => {
                    if (notification.parentNode) {
                        notification.remove();
                    }
                }, 300);
            }
        }, 5000);
    },

    addLogEntry: function(logData) {
        const container = document.getElementById('system-logs');
        if (!container) return;
        
        const logEntry = document.createElement('div');
        logEntry.className = `log-entry log-${logData.level || 'info'}`;
        
        const time = new Date().toLocaleTimeString('ar-SA');
        const levelText = {
            'info': 'INFO',
            'warning': 'WARN',
            'error': 'ERROR',
            'success': 'SUCCESS'
        }[logData.level] || 'INFO';
        
        logEntry.innerHTML = `
            <span class="log-time">${time}</span>
            <span class="log-level ${logData.level}">${levelText}</span>
            <span class="log-message">${logData.message}</span>
            ${logData.source ? `<span class="log-source">[${logData.source}]</span>` : ''}
        `;
        
        container.insertBefore(logEntry, container.firstChild);
        
        // الحفاظ على الحد الأقصى للسجلات
        while (container.children.length > 50) {
            container.removeChild(container.lastChild);
        }
        
        // تمرير إلى الأسفل تلقائياً
        container.scrollTop = 0;
    },

    clearLogs: function() {
        const container = document.getElementById('system-logs');
        if (container) {
            container.innerHTML = `
                <div class="log-entry">
                    <span class="log-time">${new Date().toLocaleTimeString('ar-SA')}</span>
                    <span class="log-level info">INFO</span>
                    <span class="log-message">تم مسح السجلات</span>
                </div>
            `;
        }
        
        this.showNotification('تم مسح سجلات النظام', 'info');
    },

    // ============================================
    // 10. نظام الصوت
    // ============================================
    initAudioSystem: function() {
        // محاولة إنشاء سياق صوتي
        try {
            this.state.audioContext = new (window.AudioContext || window.webkitAudioContext)();
        } catch (error) {
            console.warn('⚠️  لا يمكن تهيئة نظام الصوت:', error);
            this.config.soundEffects = false;
        }
    },

    playAlertSound: function(type) {
        if (!this.state.audioContext || !this.config.soundEffects) return;
        
        try {
            const oscillator = this.state.audioContext.createOscillator();
            const gainNode = this.state.audioContext.createGain();
            
            oscillator.connect(gainNode);
            gainNode.connect(this.state.audioContext.destination);
            
            // تحديد التردد بناءً على نوع التنبيه
            let frequency = 800;
            let duration = 0.2;
            
            switch(type) {
                case 'warning':
                    frequency = 600;
                    duration = 0.3;
                    break;
                case 'error':
                    frequency = 400;
                    duration = 0.4;
                    break;
                case 'success':
                    frequency = 1000;
                    duration = 0.2;
                    break;
            }
            
            oscillator.frequency.value = frequency;
            oscillator.type = 'sine';
            
            gainNode.gain.setValueAtTime(0.1, this.state.audioContext.currentTime);
            gainNode.gain.exponentialRampToValueAtTime(0.001, this.state.audioContext.currentTime + duration);
            
            oscillator.start(this.state.audioContext.currentTime);
            oscillator.stop(this.state.audioContext.currentTime + duration);
            
        } catch (error) {
            console.warn('⚠️  لا يمكن تشغيل الصوت:', error);
        }
    },

    // ============================================
    // 11. وظائف الخلفية والتحديث
    // ============================================
    startDataPolling: function() {
        // تحديث الوقت كل ثانية
        setInterval(() => {
            const timeElement = document.getElementById('system-time');
            if (timeElement) {
                timeElement.textContent = new Date().toLocaleTimeString('ar-SA');
            }
        }, 1000);
        
        // تحديث البيانات إذا كان WebSocket غير متصل
        if (!this.state.isConnected) {
            setInterval(() => {
                this.pollDataViaAJAX();
            }, this.config.refreshIntervals.normal);
        }
    },

    startSystemMonitor: function() {
        // مراقبة استخدام الموارد
        setInterval(() => {
            if (this.state.isConnected) {
                this.sendCommand('get_system_stats');
            }
        }, 5000);
    },

    pollDataViaAJAX: function() {
        // استرجاع البيانات عبر AJAX كبديل لـ WebSocket
        const endpoints = Object.values(this.config.apiEndpoints);
        
        endpoints.forEach(endpoint => {
            fetch(endpoint)
                .then(response => response.json())
                .then(data => {
                    // معالجة البيانات حسب النقطة
                    if (endpoint.includes('can-bus')) this.handleCANData(data);
                    else if (endpoint.includes('obd2')) this.handleOBDData(data);
                    else if (endpoint.includes('power')) this.handlePowerStatus(data);
                    else if (endpoint.includes('cooling')) this.handleCoolingStatus(data);
                    else if (endpoint.includes('system')) this.handleSystemStatus(data);
                })
                .catch(error => {
                    console.error(`❌ خطأ في جلب البيانات من ${endpoint}:`, error);
                });
        });
    },

    // ============================================
    // 12. التحقق من الإنذارات
    // ============================================
    checkCANAlerts: function(data) {
        const alerts = [];
        
        // فحص RPM عالي
        if (data.rpm > this.config.alerts.highRPM) {
            alerts.push({
                level: 'warning',
                message: `RPM عالي: ${Math.round(data.rpm)} (الحد: ${this.config.alerts.highRPM})`,
                source: 'CAN Bus'
            });
        }
        
        // فحص حرارة عالية
        if (data.coolant_temp > 100) {
            alerts.push({
                level: 'error',
                message: `حرارة المحرك عالية جداً: ${data.coolant_temp}°C`,
                source: 'CAN Bus'
            });
        } else if (data.coolant_temp > 90) {
            alerts.push({
                level: 'warning',
                message: `حرارة المحرك مرتفعة: ${data.coolant_temp}°C`,
                source: 'CAN Bus'
            });
        }
        
        // فحص وقود منخفض
        if (data.fuel_level !== undefined && data.fuel_level < 15) {
            alerts.push({
                level: 'warning',
                message: `مستوى الوقود منخفض: ${data.fuel_level}%`,
                source: 'CAN Bus'
            });
        }
        
        // معالجة الإنذارات
        alerts.forEach(alert => this.handleAlert(alert));
    },

    // ============================================
    // 13. إعدادات النظام
    // ============================================
    showSettings: function() {
        const modal = document.getElementById('settings-modal');
        if (modal) {
            modal.style.display = 'flex';
        }
    },

    hideSettings: function() {
        const modal = document.getElementById('settings-modal');
        if (modal) {
            modal.style.display = 'none';
        }
    },

    saveSettings: function() {
        // تحديث إعدادات التحديث
        const refreshSpeed = document.getElementById('refresh-speed');
        if (refreshSpeed) {
            this.config.refreshIntervals.normal = parseInt(refreshSpeed.value);
        }
        
        // تحديث إعدادات الصوت
        const enableSounds = document.getElementById('enable-sounds');
        if (enableSounds) {
            this.config.soundEffects = enableSounds.checked;
        }
        
        // تحديث إعدادات الإشعارات
        const enableNotifications = document.getElementById('enable-notifications');
        if (enableNotifications) {
            this.config.notificationsEnabled = enableNotifications.checked;
        }
        
        // تحديث الإعدادات الأخرى
        const enableAnimations = document.getElementById('enable-animations');
        if (enableAnimations) {
            this.config.animations = enableAnimations.checked;
        }
        
        this.showNotification('تم حفظ الإعدادات بنجاح', 'success');
        this.hideSettings();
    },

    // ============================================
    // 14. مساعدات التنسيق
    // ============================================
    formatUptime: function(seconds) {
        const days = Math.floor(seconds / 86400);
        const hours = Math.floor((seconds % 86400) / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        const secs = seconds % 60;
        
        if (days > 0) {
            return `${days} يوم ${hours} ساعة`;
        } else if (hours > 0) {
            return `${hours} ساعة ${minutes} دقيقة`;
        } else if (minutes > 0) {
            return `${minutes} دقيقة ${secs} ثانية`;
        } else {
            return `${secs} ثانية`;
        }
    },

    highlightAudioPreset: function(preset) {
        // إزالة التمييز من جميع الأزرار
        document.querySelectorAll('.audio-presets .btn').forEach(btn => {
            btn.classList.remove('active');
        });
        
        // تمييز الزر النشط
        const activeBtn = document.querySelector(`.audio-presets .btn[onclick*="${preset}"]`);
        if (activeBtn) {
            activeBtn.classList.add('active');
        }
    },

    showShutdownCountdown: function(seconds) {
        let remaining = seconds;
        
        const countdownInterval = setInterval(() => {
            if (remaining > 0) {
                this.showNotification(`سيتم إيقاف النظام خلال ${remaining} ثانية...`, 'warning');
                remaining--;
            } else {
                clearInterval(countdownInterval);
                this.showNotification('تم إيقاف النظام', 'info');
            }
        }, 1000);
    },

    // ============================================
    // 15. تدمير النظام
    // ============================================
    destroy: function() {
        console.log('🔌 إيقاف لوحة التحكم...');
        
        // إغلاق WebSocket
        if (this.state.socket) {
            this.state.socket.close();
        }
        
        // إيقاف السياق الصوتي
        if (this.state.audioContext) {
            this.state.audioContext.close();
        }
        
        // تدمير الرسوم البيانية
        Object.values(this.state.charts).forEach(chart => {
            if (chart && chart.destroy) {
                chart.destroy();
            }
        });
        
        // مسح المؤقتات
        clearInterval(this.pollingInterval);
        clearInterval(this.monitoringInterval);
        
        console.log('✅ تم إيقاف لوحة التحكم');
    },

    // ============================================
    // 16. حقن الأنماط الأساسية
    // ============================================
    injectBaseStyles: function() {
        const styles = `
            .car-dashboard {
                font-family: 'Segoe UI', 'Cairo', Arial, sans-serif;
                direction: rtl;
                background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
                color: #ffffff;
                min-height: 100vh;
                padding: 20px;
            }
            
            .dashboard-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 30px;
                padding-bottom: 15px;
                border-bottom: 2px solid rgba(255, 255, 255, 0.1);
            }
            
            .dashboard-header h1 {
                margin: 0;
                font-size: 28px;
                color: #3498db;
            }
            
            .connection-status {
                display: flex;
                align-items: center;
                gap: 10px;
                padding: 8px 15px;
                border-radius: 20px;
                background: rgba(255, 255, 255, 0.1);
            }
            
            .status-dot {
                width: 10px;
                height: 10px;
                border-radius: 50%;
            }
            
            .status-dot.active {
                background-color: #2ecc71;
                box-shadow: 0 0 10px #2ecc71;
            }
            
            .status-dot.inactive {
                background-color: #e74c3c;
            }
            
            .dashboard-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
                gap: 20px;
                margin-bottom: 30px;
            }
            
            .dashboard-card {
                background: rgba(255, 255, 255, 0.05);
                border-radius: 15px;
                padding: 20px;
                border: 1px solid rgba(255, 255, 255, 0.1);
                transition: transform 0.3s ease, box-shadow 0.3s ease;
            }
            
            .dashboard-card:hover {
                transform: translateY(-5px);
                box-shadow: 0 10px 20px rgba(0, 0, 0, 0.3);
            }
            
            .dashboard-card.full-width {
                grid-column: 1 / -1;
            }
            
            .card-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 20px;
                padding-bottom: 10px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            }
            
            .card-header h3 {
                margin: 0;
                font-size: 18px;
                color: #3498db;
            }
            
            .badge {
                padding: 4px 12px;
                border-radius: 12px;
                font-size: 12px;
                font-weight: bold;
            }
            
            .badge.connected {
                background: rgba(46, 204, 113, 0.2);
                color: #2ecc71;
                border: 1px solid #2ecc71;
            }
            
            .badge.disconnected {
                background: rgba(231, 76, 60, 0.2);
                color: #e74c3c;
                border: 1px solid #e74c3c;
            }
            
            .badge.normal {
                background: rgba(52, 152, 219, 0.2);
                color: #3498db;
                border: 1px solid #3498db;
            }
            
            .badge.warning {
                background: rgba(243, 156, 18, 0.2);
                color: #f39c12;
                border: 1px solid #f39c12;
            }
            
            .badge.danger {
                background: rgba(231, 76, 60, 0.2);
                color: #e74c3c;
                border: 1px solid #e74c3c;
            }
            
            .gauge-group {
                display: flex;
                gap: 30px;
                margin-bottom: 25px;
            }
            
            .gauge-container {
                flex: 1;
                text-align: center;
            }
            
            .gauge {
                background: rgba(0, 0, 0, 0.3);
                border-radius: 15px;
                padding: 20px;
                border: 2px solid rgba(52, 152, 219, 0.3);
            }
            
            .gauge-label {
                font-size: 14px;
                color: #95a5a6;
                margin-bottom: 10px;
            }
            
            .gauge-value {
                font-size: 48px;
                font-weight: bold;
                color: #3498db;
                margin: 10px 0;
                transition: all 0.5s ease;
            }
            
            .gauge-value.value-changing {
                color: #f39c12;
                transform: scale(1.1);
            }
            
            .gauge-unit {
                font-size: 16px;
                color: #7f8c8d;
            }
            
            .status-grid {
                display: grid;
                grid-template-columns: repeat(2, 1fr);
                gap: 15px;
            }
            
            .status-item {
                display: flex;
                align-items: center;
                gap: 10px;
                padding: 12px;
                background: rgba(255, 255, 255, 0.05);
                border-radius: 10px;
            }
            
            .status-icon {
                color: #3498db;
                font-size: 18px;
            }
            
            .status-label {
                flex: 1;
                color: #bdc3c7;
            }
            
            .status-value {
                font-weight: bold;
                color: #ecf0f1;
            }
            
            .can-messages {
                background: rgba(0, 0, 0, 0.3);
                border-radius: 10px;
                padding: 15px;
                max-height: 200px;
                overflow-y: auto;
                margin-bottom: 15px;
            }
            
            .can-message {
                display: grid;
                grid-template-columns: 80px 80px 1fr auto;
                gap: 10px;
                padding: 8px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.1);
                font-family: monospace;
                font-size: 12px;
            }
            
            .can-message:last-child {
                border-bottom: none;
            }
            
            .message-time {
                color: #7f8c8d;
            }
            
            .message-id {
                color: #f39c12;
                font-weight: bold;
            }
            
            .message-data {
                color: #2ecc71;
            }
            
            .message-desc {
                color: #3498db;
            }
            
            .empty-state {
                text-align: center;
                padding: 30px;
                color: #7f8c8d;
                font-style: italic;
            }
            
            .camera-preview {
                background: rgba(0, 0, 0, 0.5);
                border-radius: 10px;
                height: 180px;
                margin-bottom: 15px;
                display: flex;
                align-items: center;
                justify-content: center;
                overflow: hidden;
            }
            
            .camera-preview img {
                max-width: 100%;
                max-height: 100%;
                border-radius: 8px;
            }
            
            .preview-placeholder {
                text-align: center;
                color: #7f8c8d;
            }
            
            .preview-placeholder i {
                font-size: 48px;
                margin-bottom: 10px;
                display: block;
            }
            
            .battery-level {
                width: 100%;
                height: 30px;
                background: rgba(255, 255, 255, 0.1);
                border-radius: 15px;
                margin: 15px 0;
                overflow: hidden;
            }
            
            .battery-fill {
                height: 100%;
                background: #2ecc71;
                border-radius: 15px;
                transition: width 1s ease, background-color 1s ease;
            }
            
            .power-readings {
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 10px;
                margin-top: 15px;
            }
            
            .reading {
                text-align: center;
                padding: 10px;
                background: rgba(255, 255, 255, 0.05);
                border-radius: 8px;
            }
            
            .reading span {
                display: block;
                font-size: 12px;
                color: #95a5a6;
                margin-bottom: 5px;
            }
            
            .reading strong {
                font-size: 16px;
                color: #ecf0f1;
            }
            
            .temp-readings {
                margin-bottom: 15px;
            }
            
            .temp-reading {
                display: flex;
                justify-content: space-between;
                padding: 8px 0;
                border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            }
            
            .temp-reading:last-child {
                border-bottom: none;
            }
            
            .temp-chart-container {
                height: 100px;
                margin: 15px 0;
            }
            
            .volume-control {
                margin-bottom: 20px;
            }
            
            .volume-label {
                display: block;
                margin-bottom: 8px;
                color: #bdc3c7;
            }
            
            .volume-slider {
                width: 100%;
                height: 8px;
                border-radius: 4px;
                background: rgba(255, 255, 255, 0.1);
                outline: none;
                -webkit-appearance: none;
            }
            
            .volume-slider::-webkit-slider-thumb {
                -webkit-appearance: none;
                width: 20px;
                height: 20px;
                border-radius: 50%;
                background: #3498db;
                cursor: pointer;
            }
            
            .volume-value {
                display: inline-block;
                margin-top: 5px;
                padding: 2px 8px;
                background: rgba(52, 152, 219, 0.2);
                border-radius: 10px;
                font-size: 12px;
            }
            
            .audio-presets {
                display: flex;
                gap: 10px;
                margin-bottom: 20px;
                flex-wrap: wrap;
            }
            
            .audio-presets .btn {
                flex: 1;
                padding: 8px 12px;
                background: rgba(255, 255, 255, 0.1);
                border: 1px solid rgba(255, 255, 255, 0.2);
                color: #ecf0f1;
                border-radius: 8px;
                cursor: pointer;
                transition: all 0.3s ease;
            }
            
            .audio-presets .btn:hover {
                background: rgba(52, 152, 219, 0.3);
            }
            
            .audio-presets .btn.active {
                background: #3498db;
                border-color: #3498db;
            }
            
            .audio-routing {
                margin-top: 20px;
                padding-top: 15px;
                border-top: 1px solid rgba(255, 255, 255, 0.1);
            }
            
            .audio-routing h4 {
                margin: 0 0 15px 0;
                color: #3498db;
                font-size: 16px;
            }
            
            .routing-controls {
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 20px;
            }
            
            .fader-control,
            .balance-control {
                text-align: center;
            }
            
            .fader-control span,
            .balance-control span {
                display: block;
                margin-bottom: 8px;
                color: #bdc3c7;
                font-size: 14px;
            }
            
            .fader-slider,
            .balance-slider {
                width: 100%;
                height: 8px;
                border-radius: 4px;
                background: rgba(255, 255, 255, 0.1);
                outline: none;
                -webkit-appearance: none;
                transform: rotate(270deg);
            }
            
            .fader-slider::-webkit-slider-thumb,
            .balance-slider::-webkit-slider-thumb {
                -webkit-appearance: none;
                width: 20px;
                height: 20px;
                border-radius: 50%;
                background: #9b59b6;
                cursor: pointer;
            }
            
            .charts-grid {
                display: grid;
                grid-template-columns: repeat(2, 1fr);
                gap: 20px;
                height: 300px;
            }
            
            .chart-container {
                position: relative;
                height: 100%;
            }
            
            .log-container {
                background: rgba(0, 0, 0, 0.3);
                border-radius: 10px;
                padding: 15px;
                max-height: 200px;
                overflow-y: auto;
            }
            
            .log-entry {
                display: grid;
                grid-template-columns: 70px 70px 1fr auto;
                gap: 10px;
                padding: 6px 0;
                border-bottom: 1px solid rgba(255, 255, 255, 0.05);
                font-size: 12px;
            }
            
            .log-entry:last-child {
                border-bottom: none;
            }
            
            .log-time {
                color: #7f8c8d;
                font-family: monospace;
            }
            
            .log-level {
                padding: 2px 6px;
                border-radius: 4px;
                text-align: center;
                font-weight: bold;
                font-size: 10px;
            }
            
            .log-level.info {
                background: rgba(52, 152, 219, 0.2);
                color: #3498db;
            }
            
            .log-level.warning {
                background: rgba(243, 156, 18, 0.2);
                color: #f39c12;
            }
            
            .log-level.error {
                background: rgba(231, 76, 60, 0.2);
                color: #e74c3c;
            }
            
            .log-level.success {
                background: rgba(46, 204, 113, 0.2);
                color: #2ecc71;
            }
            
            .log-message {
                color: #ecf0f1;
            }
            
            .log-source {
                color: #95a5a6;
                font-style: italic;
            }
            
            .dashboard-footer {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 15px 20px;
                background: rgba(0, 0, 0, 0.3);
                border-radius: 10px;
                margin-top: 30px;
                border: 1px solid rgba(255, 255, 255, 0.1);
            }
            
            .footer-left,
            .footer-center,
            .footer-right {
                display: flex;
                align-items: center;
                gap: 20px;
            }
            
            .system-info span {
                margin-left: 15px;
                font-size: 14px;
            }
            
            .system-info i {
                margin-right: 5px;
                color: #3498db;
            }
            
            #system-time {
                font-size: 20px;
                font-weight: bold;
                color: #2ecc71;
                font-family: monospace;
            }
            
            .data-rate,
            .uptime {
                display: flex;
                align-items: center;
                gap: 8px;
                font-size: 14px;
            }
            
            .data-rate i,
            .uptime i {
                color: #f39c12;
            }
            
            .notifications-container {
                position: fixed;
                top: 20px;
                left: 20px;
                width: 300px;
                z-index: 1000;
            }
            
            .notification {
                display: flex;
                align-items: center;
                gap: 15px;
                padding: 15px;
                margin-bottom: 10px;
                background: rgba(0, 0, 0, 0.9);
                border-radius: 10px;
                border-left: 4px solid;
                animation: slideIn 0.3s ease;
                backdrop-filter: blur(10px);
            }
            
            .notification.notification-info {
                border-left-color: #3498db;
            }
            
            .notification.notification-success {
                border-left-color: #2ecc71;
            }
            
            .notification.notification-warning {
                border-left-color: #f39c12;
            }
            
            .notification.notification-error {
                border-left-color: #e74c3c;
            }
            
            .notification-icon {
                font-size: 20px;
            }
            
            .notification.notification-info .notification-icon {
                color: #3498db;
            }
            
            .notification.notification-success .notification-icon {
                color: #2ecc71;
            }
            
            .notification.notification-warning .notification-icon {
                color: #f39c12;
            }
            
            .notification.notification-error .notification-icon {
                color: #e74c3c;
            }
            
            .notification-content {
                flex: 1;
            }
            
            .notification-message {
                font-weight: bold;
                margin-bottom: 5px;
            }
            
            .notification-time {
                font-size: 11px;
                color: #95a5a6;
            }
            
            .notification-close {
                background: none;
                border: none;
                color: #95a5a6;
                cursor: pointer;
                font-size: 14px;
                padding: 0;
            }
            
            .notification.fade-out {
                animation: slideOut 0.3s ease forwards;
            }
            
            @keyframes slideIn {
                from {
                    transform: translateX(-100%);
                    opacity: 0;
                }
                to {
                    transform: translateX(0);
                    opacity: 1;
                }
            }
            
            @keyframes slideOut {
                from {
                    transform: translateX(0);
                    opacity: 1;
                }
                to {
                    transform: translateX(-100%);
                    opacity: 0;
                }
            }
            
            .settings-modal {
                display: none;
                position: fixed;
                top: 0;
                left: 0;
                right: 0;
                bottom: 0;
                background: rgba(0, 0, 0, 0.8);
                z-index: 2000;
                align-items: center;
                justify-content: center;
                backdrop-filter: blur(5px);
            }
            
            .modal-content {
                background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
                border-radius: 20px;
                width: 90%;
                max-width: 500px;
                max-height: 90vh;
                overflow-y: auto;
                border: 1px solid rgba(255, 255, 255, 0.1);
            }
            
            .modal-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 20px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            }
            
            .modal-header h3 {
                margin: 0;
                color: #3498db;
            }
            
            .close-btn {
                background: none;
                border: none;
                color: #95a5a6;
                font-size: 24px;
                cursor: pointer;
                padding: 0;
                line-height: 1;
            }
            
            .modal-body {
                padding: 20px;
            }
            
            .settings-section {
                margin-bottom: 25px;
            }
            
            .settings-section h4 {
                margin: 0 0 15px 0;
                color: #3498db;
                font-size: 16px;
            }
            
            .setting-item {
                margin-bottom: 15px;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }
            
            .setting-item label {
                color: #ecf0f1;
            }
            
            .setting-item select {
                background: rgba(255, 255, 255, 0.1);
                border: 1px solid rgba(255, 255, 255, 0.2);
                color: #ecf0f1;
                padding: 8px 12px;
                border-radius: 8px;
                min-width: 150px;
            }
            
            .setting-item input[type="checkbox"] {
                margin-left: 10px;
            }
            
            .modal-footer {
                display: flex;
                justify-content: flex-end;
                gap: 10px;
                padding: 20px;
                border-top: 1px solid rgba(255, 255, 255, 0.1);
            }
            
            .btn {
                padding: 10px 20px;
                border: none;
                border-radius: 8px;
                cursor: pointer;
                font-weight: bold;
                transition: all 0.3s ease;
                display: inline-flex;
                align-items: center;
                gap: 8px;
            }
            
            .btn-primary {
                background: #3498db;
                color: white;
            }
            
            .btn-primary:hover {
                background: #2980b9;
            }
            
            .btn-secondary {
                background: rgba(255, 255, 255, 0.1);
                color: #ecf0f1;
                border: 1px solid rgba(255, 255, 255, 0.2);
            }
            
            .btn-secondary:hover {
                background: rgba(255, 255, 255, 0.2);
            }
            
            .btn-success {
                background: #2ecc71;
                color: white;
            }
            
            .btn-success:hover {
                background: #27ae60;
            }
            
            .btn-warning {
                background: #f39c12;
                color: white;
            }
            
            .btn-warning:hover {
                background: #d68910;
            }
            
            .btn-info {
                background: #3498db;
                color: white;
            }
            
            .btn-info:hover {
                background: #2980b9;
            }
            
            .btn-outline {
                background: transparent;
                border: 1px solid rgba(255, 255, 255, 0.3);
                color: #ecf0f1;
            }
            
            .btn-outline:hover {
                background: rgba(255, 255, 255, 0.1);
            }
            
            .btn-sm {
                padding: 6px 12px;
                font-size: 12px;
            }
            
            .last-update {
                font-size: 12px;
                color: #7f8c8d;
            }
            
            /* التمرير المخصص */
            ::-webkit-scrollbar {
                width: 8px;
                height: 8px;
            }
            
            ::-webkit-scrollbar-track {
                background: rgba(255, 255, 255, 0.1);
                border-radius: 4px;
            }
            
            ::-webkit-scrollbar-thumb {
                background: rgba(52, 152, 219, 0.5);
                border-radius: 4px;
            }
            
            ::-webkit-scrollbar-thumb:hover {
                background: rgba(52, 152, 219, 0.7);
            }
            
            /* تفاعلات الجوال */
            @media (max-width: 768px) {
                .dashboard-grid {
                    grid-template-columns: 1fr;
                }
                
                .gauge-group {
                    flex-direction: column;
                }
                
                .charts-grid {
                    grid-template-columns: 1fr;
                    height: 600px;
                }
                
                .dashboard-footer {
                    flex-direction: column;
                    gap: 15px;
                    text-align: center;
                }
                
                .notifications-container {
                    width: calc(100% - 40px);
                }
            }
            
            /* تحسينات للعرض المظلم */
            @media (prefers-color-scheme: light) {
                .car-dashboard {
                    background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
                    color: #2c3e50;
                }
                
                .dashboard-card {
                    background: rgba(255, 255, 255, 0.9);
                    border: 1px solid rgba(0, 0, 0, 0.1);
                }
                
                .status-item,
                .reading,
                .log-container,
                .can-messages {
                    background: rgba(0, 0, 0, 0.05);
                }
                
                .dashboard-footer {
                    background: rgba(0, 0, 0, 0.05);
                }
            }
        `;
        
        const styleSheet = document.createElement('style');
        styleSheet.textContent = styles;
        document.head.appendChild(styleSheet);
    },

    // ============================================
    // 17. مستمعات الأحداث
    // ============================================
    initEventListeners: function() {
        // إعدادات اختصارات لوحة المفاتيح
        document.addEventListener('keydown', (e) => {
            // Ctrl + R لتحديث البيانات
            if (e.ctrlKey && e.key === 'r') {
                e.preventDefault();
                this.requestInitialData();
                this.showNotification('تم تحديث البيانات يدوياً', 'info');
            }
            
            // Ctrl + S لإظهار الإعدادات
            if (e.ctrlKey && e.key === 's') {
                e.preventDefault();
                this.showSettings();
            }
            
            // Ctrl + L لمسح السجلات
            if (e.ctrlKey && e.key === 'l') {
                e.preventDefault();
                this.clearLogs();
            }
            
            // ESC لإغلاق النوافذ المنبثقة
            if (e.key === 'Escape') {
                this.hideSettings();
            }
        });
        
        // تحديث الواجهة عند تغيير حجم النافذة
        window.addEventListener('resize', () => {
            // إعادة حساب الرسوم البيانية
            Object.values(this.state.charts).forEach(chart => {
                if (chart && chart.resize) {
                    chart.resize();
                }
            });
        });
        
        // منع إغلاق الصفحة بدون تحذير أثناء نقل البيانات
        window.addEventListener('beforeunload', (e) => {
            if (this.state.isConnected) {
                const message = 'أنت على وشك مغادرة صفحة التحكم. هل أنت متأكد؟';
                e.returnValue = message;
                return message;
            }
        });
    },

    // ============================================
    // 18. تحديث الواجهة العامة
    // ============================================
    updateUI: function() {
        // تحديث الوقت
        const updateTime = () => {
            const timeElement = document.getElementById('system-time');
            if (timeElement) {
                timeElement.textContent = new Date().toLocaleTimeString('ar-SA');
            }
        };
        
        setInterval(updateTime, 1000);
        updateTime(); // تحديث فوري
        
        // تحديث مؤشرات الاتصال
        this.updateConnectionStatus(this.state.isConnected);
    },

    initControlPanels: function() {
        // إضافة أزرار التحكم إذا لم تكن موجودة
        const controlPanel = document.createElement('div');
        controlPanel.className = 'control-panel';
        controlPanel.innerHTML = `
            <button class="btn btn-primary" onclick="CarDashboard.showSettings()">
                <i class="fas fa-cog"></i> الإعدادات
            </button>
            <button class="btn btn-secondary" onclick="CarDashboard.requestInitialData()">
                <i class="fas fa-sync-alt"></i> تحديث
            </button>
        `;
        
        const header = document.querySelector('.dashboard-header');
        if (header) {
            header.appendChild(controlPanel);
        }
    },

    initStatusIndicators: function() {
        // يمكن إضافة مؤشرات إضافية هنا
    },

    initAlertSystem: function() {
        // تم تهيئة نظام الإنذارات في handleAlert
    }
};

// ============================================
// 19. تهيئة النظام عند تحميل الصفحة
// ============================================
document.addEventListener('DOMContentLoaded', function() {
    // تأخير بسيط لضمان تحميل جميع العناصر
    setTimeout(() => {
        CarDashboard.init();
    }, 100);
});

// ============================================
// 20. جعل النظام متاحاً عالمياً
// ============================================
window.CarDashboard = CarDashboard;

// دعم ES6 modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = CarDashboard;
}