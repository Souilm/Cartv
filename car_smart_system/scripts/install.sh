#!/bin/bash
# سكريبت التثبيت التلقائي لنظام السيارة الذكية

set -e  # إيقاف عند أي خطأ

# الألوان للرسائل
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_header() {
    echo -e "\n${BLUE}==========================================${NC}"
    echo -e "${BLUE}   🚗 نظام السيارة الذكية - التثبيت      ${NC}"
    echo -e "${BLUE}==========================================${NC}\n"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_info() {
    echo -e "${BLUE}📋 $1${NC}"
}

# التحقق من صلاحيات root
check_root() {
    if [ "$EUID" -ne 0 ]; then 
        print_error "يجب تشغيل السكريبت بصلاحيات root"
        echo "استخدم: sudo $0"
        exit 1
    fi
}

# تحديث النظام
update_system() {
    print_info "تحديث النظام..."
    apt update
    apt upgrade -y
    print_success "تم تحديث النظام"
}

# تثبيت المكتبات النظامية
install_system_packages() {
    print_info "تثبيت المكتبات النظامية..."
    
    apt install -y \
        python3-pip \
        python3-venv \
        python3-dev \
        git \
        vim \
        htop \
        net-tools \
        i2c-tools \
        spi-tools \
        v4l-utils \
        ffmpeg \
        libopenblas-dev \
        libatlas-base-dev \
        libjasper-dev \
        libqtgui4 \
        libqt4-test \
        libhdf5-dev \
        libhdf5-serial-dev
    
    print_success "تم تثبيت المكتبات النظامية"
}

# تفعيل واجهات النظام
enable_interfaces() {
    print_info "تفعيل واجهات النظام..."
    
    # تفعيل SPI
    if ! grep -q "dtparam=spi=on" /boot/config.txt; then
        echo "dtparam=spi=on" >> /boot/config.txt
    fi
    
    # تفعيل I2C
    if ! grep -q "dtparam=i2c_arm=on" /boot/config.txt; then
        echo "dtparam=i2c_arm=on" >> /boot/config.txt
    fi
    
    # تفعيل الكاميرا
    if ! grep -q "start_x=1" /boot/config.txt; then
        echo "start_x=1" >> /boot/config.txt
    fi
    
    # إضافة MCP2515 للـ CAN Bus
    if ! grep -q "dtoverlay=mcp2515-can0" /boot/config.txt; then
        echo "dtoverlay=mcp2515-can0,oscillator=16000000,interrupt=25" >> /boot/config.txt
        echo "dtoverlay=spi-bcm2835" >> /boot/config.txt
    fi
    
    print_success "تم تفعيل الواجهات"
}

# إنشاء مستخدم للنظام
setup_user() {
    print_info "إعداد مستخدم النظام..."
    
    # إضافة المستخدم إلى المجموعات المطلوبة
    usermod -a -G gpio,spi,i2c,video,dialout pi
    
    # إنشاء المجلدات
    mkdir -p /opt/car_system/{logs,config,data,backups}
    chown -R pi:pi /opt/car_system
    chmod -R 755 /opt/car_system
    
    print_success "تم إعداد المستخدم والمجلدات"
}

# إنشاء بيئة بايثون افتراضية
setup_python_env() {
    print_info "إنشاء بيئة بايثون افتراضية..."
    
    # إنشاء البيئة
    python3 -m venv /opt/car_system/venv
    
    # تنشيط البيئة
    source /opt/car_system/venv/bin/activate
    
    # تحديث pip
    pip install --upgrade pip setuptools wheel
    
    print_success "تم إنشاء البيئة الافتراضية"
}

# تثبيت متطلبات بايثون
install_python_requirements() {
    print_info "تثبيت متطلبات بايثون..."
    
    # تثبيت من ملف requirements
    if [ -f "requirements.txt" ]; then
        pip install -r requirements.txt
    else
        # تثبيت يدوي إذا لم يوجد الملف
        pip install \
            RPi.GPIO \
            spidev \
            smbus2 \
            python-can==4.3.1 \
            python-obd==0.7.1 \
            pyserial==3.5 \
            opencv-python==4.8.1 \
            numpy==1.24.3 \
            pyaudio==0.2.13 \
            psutil==5.9.6 \
            gpiozero==2.0 \
            flask==3.0.0 \
            pyyaml==6.0 \
            pandas==2.1.4
    fi
    
    print_success "تم تثبيت متطلبات بايثون"
}

# نسخ ملفات النظام
copy_system_files() {
    print_info "نسخ ملفات النظام..."
    
    # نسخ الملفات
    cp -r . /opt/car_system/
    
    # صلاحيات الملفات
    chmod +x /opt/car_system/main.py
    chmod +x /opt/car_system/scripts/*.sh
    
    # صلاحيات المجلدات
    chmod 755 /opt/car_system
    chmod 777 /opt/car_system/logs
    chmod 777 /opt/car_system/data
    
    print_success "تم نسخ ملفات النظام"
}

# إعداد خدمة systemd
setup_systemd_service() {
    print_info "إعداد خدمة systemd..."
    
    # نسخ ملف الخدمة
    if [ -f "car_system.service" ]; then
        cp car_system.service /etc/systemd/system/
    else
        # إنشاء ملف خدمة إذا لم يوجد
        cat > /etc/systemd/system/car_system.service << EOF
[Unit]
Description=Car Smart System
After=multi-user.target

[Service]
Type=simple
User=pi
WorkingDirectory=/opt/car_system
Environment="PATH=/opt/car_system/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
ExecStart=/opt/car_system/venv/bin/python /opt/car_system/main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
    fi
    
    # إعادة تحميل systemd
    systemctl daemon-reload
    
    # تفعيل الخدمة
    systemctl enable car_system.service
    
    print_success "تم إعداد خدمة systemd"
}

# إعداد CAN Bus
setup_can_bus() {
    print_info "إعداد CAN Bus..."
    
    # إضافة تكوين الشبكة
    cat > /etc/network/interfaces.d/can0 << EOF
auto can0
iface can0 can static
    bitrate 500000
    up /sbin/ip link set \$IFACE up
    down /sbin/ip link set \$IFACE down
EOF
    
    print_success "تم إعداد CAN Bus"
}

# إنشاء سكريبتات مساعدة
create_helper_scripts() {
    print_info "إنشاء سكريبتات مساعدة..."
    
    # سكريبت بدء النظام
    cat > /usr/local/bin/car-start << 'EOF'
#!/bin/bash
echo "🚗 بدء نظام السيارة الذكية..."
sudo systemctl start car_system.service
sudo systemctl status car_system.service --no-pager
EOF
    
    # سكريبت إيقاف النظام
    cat > /usr/local/bin/car-stop << 'EOF'
#!/bin/bash
echo "🛑 إيقاف نظام السيارة الذكية..."
sudo systemctl stop car_system.service
echo "النظام متوقف"
EOF
    
    # سكريبت حالة النظام
    cat > /usr/local/bin/car-status << 'EOF'
#!/bin/bash
echo "📊 حالة نظام السيارة الذكية:"
sudo systemctl status car_system.service --no-pager
EOF
    
    # سكريبت السجلات
    cat > /usr/local/bin/car-logs << 'EOF'
#!/bin/bash
echo "📝 سجلات النظام (اضغط Ctrl+C للخروج):"
sudo journalctl -u car_system.service -f
EOF
    
    # سكريبت التحديث
    cat > /usr/local/bin/car-update << 'EOF'
#!/bin/bash
echo "🔄 تحديث نظام السيارة الذكية..."
cd /opt/car_system
sudo git pull
sudo systemctl restart car_system.service
echo "✅ تم التحديث"
EOF
    
    # صلاحيات التنفيذ
    chmod +x /usr/local/bin/car-*
    
    print_success "تم إنشاء السكريبتات المساعدة"
}

# إعدادات الشبكة
setup_network() {
    print_info "إعدادات الشبكة..."
    
    # تعيين اسم مضيف
    read -p "أدخل اسم للرازبيري باي (افتراضي: car-system): " hostname
    hostname=${hostname:-car-system}
    hostnamectl set-hostname "$hostname"
    
    # تعيين كلمة مرور لـ pi
    print_warning "سيتم تعيين كلمة مرور للمستخدم pi"
    passwd pi
    
    print_success "تم إعداد الشبكة"
}

# اختبار النظام
test_system() {
    print_info "اختبار النظام..."
    
    # اختبار Python
    if /opt/car_system/venv/bin/python -c "import RPi.GPIO; print('✅ GPIO جاهز')"; then
        print_success "Python يعمل"
    else
        print_error "Python به مشكلة"
    fi
    
    # اختبار المكتبات
    libraries=("can" "obd" "cv2" "numpy" "flask")
    for lib in "${libraries[@]}"; do
        if /opt/car_system/venv/bin/python -c "import $lib; print(f'✅ $lib جاهز')"; then
            print_success "$lib مثبت"
        else
            print_error "$lib غير مثبت"
        fi
    done
    
    print_success "تم اختبار النظام"
}

# عرض معلومات التثبيت
show_installation_info() {
    print_header
    echo -e "${GREEN}🎉 تم تثبيت نظام السيارة الذكية بنجاح!${NC}\n"
    
    echo -e "${BLUE}📋 معلومات التثبيت:${NC}"
    echo "  📍 المسار: /opt/car_system"
    echo "  👤 المستخدم: pi"
    echo "  🌐 اسم المضيف: $(hostname)"
    echo "  🔗 واجهة الويب: http://$(hostname -I | awk '{print $1}'):5000"
    echo "  🐍 بيئة Python: /opt/car_system/venv"
    
    echo -e "\n${BLUE}🎮 أوامر التحكم:${NC}"
    echo "  car-start    - بدء النظام"
    echo "  car-stop     - إيقاف النظام"
    echo "  car-status   - حالة النظام"
    echo "  car-logs     - مشاهدة السجلات"
    echo "  car-update   - تحديث النظام"
    
    echo -e "\n${BLUE}🔧 الخطوات التالية:${NC}"
    echo "  1. أعد تشغيل النظام: sudo reboot"
    echo "  2. النظام سيبدأ تلقائياً"
    echo "  3. افتح المتصفح على: http://$(hostname -I | awk '{print $1}'):5000"
    echo "  4. راجع ملف config/settings.json للتخصيص"
    
    echo -e "\n${YELLOW}⚠️  ملاحظات مهمة:${NC}"
    echo "  • تأكد من توصيل MCP2515 قبل التشغيل"
    echo "  • ضع كاميرا CSI في المنفذ المخصص"
    echo "  • تحقق من توصيلات GPIO حسب مخطط التوصيل"
    
    echo -e "\n${GREEN}🚀 جاهز للانطلاق!${NC}"
}

# الدالة الرئيسية
main() {
    print_header
    
    check_root
    update_system
    install_system_packages
    enable_interfaces
    setup_user
    setup_python_env
    install_python_requirements
    copy_system_files
    setup_systemd_service
    setup_can_bus
    create_helper_scripts
    setup_network
    test_system
    
    show_installation_info
    
    # سؤال عن إعادة التشغيل
    echo -e "\n"
    read -p "هل تريد إعادة التشغيل الآن؟ (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_info "جاري إعادة التشغيل..."
        reboot
    fi
}

# تشغيل التثبيت
main "$@"