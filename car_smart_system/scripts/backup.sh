#!/bin/bash
# ============================================
# سكريبت النسخ الاحتياطي لنظام السيارة الذكية
# إصدار: 2.0 | تاريخ: 2024
# ============================================

# تلوين النصوص
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# إعدادات النظام
BACKUP_DIR="/var/backups/car-system"
LOG_DIR="/var/log/car-system"
SYS_CONFIG="/etc/car-system"
APP_DIR="/home/pi/car-smart-system"
MAX_BACKUPS=10
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="car-system-backup-$DATE"
BACKUP_PATH="$BACKUP_DIR/$BACKUP_NAME.tar.gz"
REMOTE_SERVER="user@backup-server:/backups/car-system/"
ENCRYPT_KEY="/etc/car-system/backup.key"

# وظائف المساعدة
print_header() {
    echo -e "${BLUE}"
    echo "==========================================="
    echo "   نظام النسخ الاحتياطي للسيارة الذكية"
    echo "==========================================="
    echo -e "${NC}"
}

print_success() {
    echo -e "${GREEN}[✓] $1${NC}"
}

print_error() {
    echo -e "${RED}[✗] $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}[!] $1${NC}"
}

print_info() {
    echo -e "${BLUE}[i] $1${NC}"
}

# التحقق من صلاحيات المستخدم
check_root() {
    if [ "$EUID" -ne 0 ]; then 
        print_error "يجب تشغيل السكريبت كـ root (sudo)"
        exit 1
    fi
}

# التحقق من وجود المسارات
check_directories() {
    print_info "التحقق من المسارات المطلوبة..."
    
    for dir in "$BACKUP_DIR" "$LOG_DIR"; do
        if [ ! -d "$dir" ]; then
            print_warning "المجلد $dir غير موجود، جاري إنشاؤه..."
            mkdir -p "$dir"
            chmod 755 "$dir"
        fi
    done
    
    if [ ! -d "$APP_DIR" ]; then
        print_error "المجلد الرئيسي للنظام غير موجود: $APP_DIR"
        exit 1
    fi
}

# إنشاء سجل النسخ الاحتياطي
create_backup_log() {
    local log_file="$LOG_DIR/backup-$DATE.log"
    
    echo "=== سجل النسخ الاحتياطي ===" > "$log_file"
    echo "الوقت: $(date)" >> "$log_file"
    echo "اسم النسخة: $BACKUP_NAME" >> "$log_file"
    echo "المسار: $BACKUP_PATH" >> "$log_file"
    
    # معلومات النظام
    echo -e "\n=== معلومات النظام ===" >> "$log_file"
    uname -a >> "$log_file"
    df -h >> "$log_file"
    free -h >> "$log_file"
    
    # معلومات التطبيق
    echo -e "\n=== معلومات التطبيق ===" >> "$log_file"
    du -sh "$APP_DIR" >> "$log_file"
    ls -la "$APP_DIR" | wc -l | awk '{print "عدد الملفات: "$1}' >> "$log_file"
    
    echo "$log_file"
}

# النسخ الاحتياطي لقاعدة البيانات
backup_database() {
    local db_backup="$BACKUP_DIR/db-backup-$DATE.sql"
    
    print_info "جاري نسخ قاعدة البيانات احتياطياً..."
    
    # نسخ قاعدة بيانات PostgreSQL إذا موجودة
    if systemctl is-active --quiet postgresql; then
        sudo -u postgres pg_dumpall > "$db_backup"
        
        if [ $? -eq 0 ]; then
            print_success "تم نسخ قاعدة بيانات PostgreSQL بنجاح"
            echo "$db_backup"
        else
            print_error "فشل نسخ قاعدة بيانات PostgreSQL"
            return 1
        fi
    fi
    
    # نسخ قاعدة بيانات SQLite إذا موجودة
    local sqlite_db="$APP_DIR/data/car-system.db"
    if [ -f "$sqlite_db" ]; then
        cp "$sqlite_db" "$BACKUP_DIR/car-system.db-$DATE.backup"
        print_success "تم نسخ قاعدة بيانات SQLite بنجاح"
    fi
}

# النسخ الاحتياطي للملفات
backup_files() {
    print_info "جاري جمع الملفات للنسخ الاحتياطي..."
    
    # قائمة الملفات والمجلدات المهمة
    local backup_list="/tmp/backup-list-$DATE.txt"
    
    cat > "$backup_list" << EOF
# الملفات المهمة لنظام السيارة الذكية
$APP_DIR
$SYS_CONFIG
/etc/network/interfaces
/etc/dhcpcd.conf
/etc/wpa_supplicant/wpa_supplicant.conf
/etc/systemd/system/car-system.service
/etc/udev/rules.d/99-car-system.rules
/home/pi/.bashrc
/home/pi/.profile
EOF
    
    # إضافة الملفات الديناميكية
    find /etc/car-system -type f -name "*.conf" >> "$backup_list" 2>/dev/null
    find /etc/car-system -type f -name "*.json" >> "$backup_list" 2>/dev/null
    
    print_info "جاري إنشاء الأرشيف..."
    
    # إنشاء الأرشيف
    tar -czf "$BACKUP_PATH" \
        --files-from="$backup_list" \
        --exclude="*.pyc" \
        --exclude="__pycache__" \
        --exclude="node_modules" \
        --exclude=".git" \
        --exclude="*.log" \
        --exclude="*.tmp" \
        2>/dev/null
    
    if [ $? -eq 0 ]; then
        print_success "تم إنشاء الأرشيف بنجاح: $(du -h "$BACKUP_PATH" | cut -f1)"
        echo "$BACKUP_PATH"
    else
        print_error "فشل إنشاء الأرشيف"
        return 1
    fi
    
    # تنظيف الملف المؤقت
    rm -f "$backup_list"
}

# تشفير النسخة الاحتياطية
encrypt_backup() {
    if [ -f "$ENCRYPT_KEY" ]; then
        print_info "جاري تشفير النسخة الاحتياطية..."
        
        local encrypted_backup="$BACKUP_PATH.gpg"
        gpg --batch --yes --passphrase-file "$ENCRYPT_KEY" \
            -c -o "$encrypted_backup" "$BACKUP_PATH"
        
        if [ $? -eq 0 ]; then
            print_success "تم تشفير النسخة الاحتياطية"
            rm -f "$BACKUP_PATH"
            BACKUP_PATH="$encrypted_backup"
        else
            print_warning "فشل التشفير، سيتم الاحتفاظ بالنسخة غير المشفرة"
        fi
    fi
}

# التحقق من سلامة النسخة الاحتياطية
verify_backup() {
    print_info "جاري التحقق من سلامة النسخة الاحتياطية..."
    
    if [[ "$BACKUP_PATH" == *.gpg ]]; then
        # التحقق من الأرشيف المشفر
        gpg --batch --passphrase-file "$ENCRYPT_KEY" \
            --verify "$BACKUP_PATH" 2>/dev/null
        
        if [ $? -eq 0 ]; then
            print_success "النسخة المشفرة سليمة"
        else
            print_error "النسخة المشفرة تالفة!"
            return 1
        fi
    else
        # التحقق من الأرشيف العادي
        tar -tzf "$BACKUP_PATH" > /dev/null 2>&1
        
        if [ $? -eq 0 ]; then
            print_success "النسخة الاحتياطية سليمة"
        else
            print_error "النسخة الاحتياطية تالفة!"
            return 1
        fi
    fi
}

# النسخ الاحتياطي عن بعد
remote_backup() {
    if [ -n "$REMOTE_SERVER" ]; then
        print_info "جاري رفع النسخة الاحتياطية للخادم البعيد..."
        
        scp "$BACKUP_PATH" "$REMOTE_SERVER"
        
        if [ $? -eq 0 ]; then
            print_success "تم رفع النسخة للخادم البعيد بنجاح"
        else
            print_error "فشل رفع النسخة للخادم البعيد"
        fi
    fi
}

# تنظيف النسخ القديمة
clean_old_backups() {
    print_info "جاري تنظيف النسخ القديمة..."
    
    local backups=("$BACKUP_DIR"/*.tar.gz "$BACKUP_DIR"/*.tar.gz.gpg)
    local count=${#backups[@]}
    
    if [ $count -gt $MAX_BACKUPS ]; then
        # فرز الملفات حسب تاريخ الإنشاء
        local sorted_backups=($(ls -t "$BACKUP_DIR"/*.tar.gz* 2>/dev/null))
        local to_delete=$(($count - $MAX_BACKUPS))
        
        for ((i=MAX_BACKUPS; i<${#sorted_backups[@]}; i++)); do
            local old_backup="${sorted_backups[$i]}"
            print_warning "حذف نسخة قديمة: $(basename "$old_backup")"
            rm -f "$old_backup"
        done
        
        print_success "تم حذف $to_delete نسخة قديمة"
    else
        print_info "لا توجد نسخ قديمة للحذف"
    fi
}

# إنشاء تقرير النسخ الاحتياطي
create_backup_report() {
    local report_file="$LOG_DIR/backup-report-$DATE.txt"
    local log_file="$1"
    
    cat > "$report_file" << EOF
تقرير النسخ الاحتياطي لنظام السيارة الذكية
==========================================
تاريخ الإنشاء: $(date)
اسم النسخة: $BACKUP_NAME
حجم النسخة: $(du -h "$BACKUP_PATH" | cut -f1)

ملخص العملية:
-------------

$(tail -20 "$log_file")

تفاصيل النظام:
--------------
$(df -h / | tail -1)
$(free -h | grep Mem)

التوصيات:
---------
1. احتفظ بالنسخة الاحتياطية في مكان آمن
2. اختبر استعادة النظام بشكل دوري
3. حافظ على تحديث سكريبت النسخ الاحتياطي

EOF
    
    print_success "تم إنشاء التقرير: $report_file"
}

# النسخ الاحتياطي للإعدادات المهمة
backup_critical_configs() {
    print_info "جاري نسخ الإعدادات الحرجة..."
    
    local config_backup_dir="$BACKUP_DIR/configs-$DATE"
    mkdir -p "$config_backup_dir"
    
    # نسخ إعدادات الشبكة
    cp -r /etc/network "$config_backup_dir/"
    cp /etc/dhcpcd.conf "$config_backup_dir/"
    cp /etc/hosts "$config_backup_dir/"
    cp /etc/hostname "$config_backup_dir/"
    
    # نسخ إعدادات النظام
    cp /etc/fstab "$config_backup_dir/"
    cp /etc/crontab "$config_backup_dir/"
    
    # نسخ إعدادات التطبيق
    cp -r "$SYS_CONFIG" "$config_backup_dir/" 2>/dev/null
    
    # أذونات الملفات
    getfacl -R "$APP_DIR" > "$config_backup_dir/permissions.txt" 2>/dev/null
    
    # إنشاء أرشيف للإعدادات
    tar -czf "$BACKUP_DIR/configs-$DATE.tar.gz" -C "$BACKUP_DIR" "configs-$DATE"
    rm -rf "$config_backup_dir"
    
    print_success "تم نسخ الإعدادات الحرجة"
}

# النسخ الاحتياطي لسجلات النظام
backup_logs() {
    print_info "جاري نسخ سجلات النظام..."
    
    local logs_backup="$BACKUP_DIR/logs-$DATE.tar.gz"
    
    # جمع السجلات المهمة
    tar -czf "$logs_backup" \
        "/var/log/syslog" \
        "/var/log/kern.log" \
        "/var/log/daemon.log" \
        "$LOG_DIR" \
        2>/dev/null
    
    if [ -f "$logs_backup" ]; then
        print_success "تم نسخ سجلات النظام"
    fi
}

# النسخ الاحتياطي للمكتبات المثبتة
backup_packages() {
    print_info "جاري نسخ قائمة الحزم المثبتة..."
    
    # حزم Python
    pip3 freeze > "$BACKUP_DIR/python-packages-$DATE.txt"
    
    # حزم النظام (Debian/Ubuntu)
    dpkg --get-selections > "$BACKUP_DIR/deb-packages-$DATE.txt"
    
    # حزم Node.js إذا موجودة
    if command -v npm &> /dev/null; then
        npm list -g --depth=0 > "$BACKUP_DIR/npm-packages-$DATE.txt" 2>/dev/null
    fi
    
    print_success "تم نسخ قائمة الحزم المثلتة"
}

# النسخ الاحتياطي الكامل
full_backup() {
    print_header
    
    # التحقق من المتطلبات
    check_root
    check_directories
    
    # إنشاء سجل النسخ الاحتياطي
    local log_file=$(create_backup_log)
    
    # بدء النسخ الاحتياطي
    echo "بدء النسخ الاحتياطي في: $(date)" | tee -a "$log_file"
    
    # 1. نسخ قاعدة البيانات
    backup_database | tee -a "$log_file"
    
    # 2. نسخ الملفات الرئيسية
    if backup_files | tee -a "$log_file"; then
        # 3. تشفير النسخة الاحتياطية
        encrypt_backup | tee -a "$log_file"
        
        # 4. التحقق من السلامة
        if verify_backup | tee -a "$log_file"; then
            # 5. نسخ إضافي للإعدادات
            backup_critical_configs | tee -a "$log_file"
            backup_logs | tee -a "$log_file"
            backup_packages | tee -a "$log_file"
            
            # 6. النسخ للخادم البعيد
            remote_backup | tee -a "$log_file"
            
            # 7. تنظيف النسخ القديمة
            clean_old_backups | tee -a "$log_file"
            
            # 8. إنشاء التقرير
            create_backup_report "$log_file" | tee -a "$log_file"
            
            print_success "اكتمل النسخ الاحتياطي بنجاح!"
            print_info "تفاصيل النسخة: $BACKUP_PATH"
        else
            print_error "فشل التحقق من سلامة النسخة الاحتياطية"
            exit 1
        fi
    else
        print_error "فشل إنشاء النسخة الاحتياطية"
        exit 1
    fi
    
    echo "اكتمل النسخ الاحتياطي في: $(date)" | tee -a "$log_file"
}

# النسخ الاحتياطي السريع
quick_backup() {
    print_info "بدء النسخ الاحتياطي السريع..."
    
    check_directories
    
    # نسخ الملفات الرئيسية فقط
    if backup_files; then
        verify_backup
        print_success "اكتمل النسخ الاحتياطي السريع"
    else
        print_error "فشل النسخ الاحتياطي السريع"
    fi
}

# استعراض النسخ الاحتياطية
list_backups() {
    print_info "النسخ الاحتياطية المتوفرة:"
    echo ""
    
    ls -lh "$BACKUP_DIR"/*.tar.gz* 2>/dev/null | \
        awk '{print $6" "$7" "$8" "$5" "$9}' | \
        while read line; do
            echo -e "${BLUE}$line${NC}"
        done
    
    echo ""
    du -sh "$BACKUP_DIR"
}

# استعادة النظام من نسخة احتياطية
restore_backup() {
    local backup_file="$1"
    
    if [ -z "$backup_file" ]; then
        print_error "يجب تحديد مسار النسخة الاحتياطية"
        echo "الاستخدام: $0 restore /مسار/الى/النسخة.tar.gz"
        exit 1
    fi
    
    if [ ! -f "$backup_file" ]; then
        print_error "النسخة الاحتياطية غير موجودة: $backup_file"
        exit 1
    fi
    
    print_warning "تحذير: هذه العملية ستعيد كتابة الملفات الحالية!"
    read -p "هل أنت متأكد من الاستعادة؟ (نعم/لا): " confirm
    
    if [[ "$confirm" != "نعم" ]]; then
        print_info "تم إلغاء العملية"
        exit 0
    fi
    
    print_info "جاري استعادة النظام من: $(basename "$backup_file")"
    
    # إيقاف الخدمات
    systemctl stop car-system.service 2>/dev/null
    
    # استخراج الأرشيف
    if [[ "$backup_file" == *.gpg ]]; then
        # فك تشفير ثم استخراج
        local temp_backup="/tmp/restore-$$.tar.gz"
        gpg --batch --passphrase-file "$ENCRYPT_KEY" \
            -d -o "$temp_backup" "$backup_file"
        
        if [ $? -eq 0 ]; then
            tar -xzf "$temp_backup" -C /
            rm -f "$temp_backup"
        else
            print_error "فشل فك تشفير النسخة الاحتياطية"
            exit 1
        fi
    else
        # استخراج مباشر
        tar -xzf "$backup_file" -C /
    fi
    
    # إعادة تشغيل الخدمات
    systemctl daemon-reload
    systemctl start car-system.service 2>/dev/null
    
    print_success "تم استعادة النظام بنجاح"
    print_warning "يجب إعادة تشغيل النظام لتطبيق جميع التغييرات"
}

# عرض المساعدة
show_help() {
    cat << EOF
سكريبت النسخ الاحتياطي لنظام السيارة الذكية

الاستخدام:
  $0 [خيار]

الخيارات:
  full       - نسخ احتياطي كامل (افتراضي)
  quick      - نسخ احتياطي سريع للملفات الرئيسية
  list       - عرض النسخ الاحتياطية المتوفرة
  restore    - استعادة النظام من نسخة احتياطية
  help       - عرض هذه المساعدة

الأمثلة:
  $0 full              # نسخ احتياطي كامل
  $0 quick             # نسخ احتياطي سريع
  $0 list              # عرض النسخ الاحتياطية
  $0 restore backup.tar.gz # استعادة من نسخة احتياطية

إعدادات تلقائية:
  يمكن إضافة السكريبت إلى crontab للنسخ التلقائي:
  0 2 * * * /usr/local/bin/backup.sh full > /dev/null 2>&1

EOF
}

# الدالة الرئيسية
main() {
    local action="${1:-full}"
    
    case "$action" in
        "full")
            full_backup
            ;;
        "quick")
            quick_backup
            ;;
        "list")
            list_backups
            ;;
        "restore")
            restore_backup "$2"
            ;;
        "help"|"--help"|"-h")
            show_help
            ;;
        *)
            print_error "خيار غير معروف: $action"
            show_help
            exit 1
            ;;
    esac
}

# تشغيل الدالة الرئيسية
main "$@"