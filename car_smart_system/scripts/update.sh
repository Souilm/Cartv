#!/bin/bash
# ============================================
# سكريبت التحديث لنظام السيارة الذكية
# إصدار: 2.0 | تاريخ: 2024
# ============================================

# تلوين النصوص
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# إعدادات النظام
APP_DIR="/home/pi/car-smart-system"
BACKUP_DIR="/var/backups/car-system"
LOG_DIR="/var/log/car-system"
UPDATE_LOG="$LOG_DIR/update-$(date +%Y%m%d_%H%M%S).log"
GIT_REPO="https://github.com/your-username/car-smart-system.git"
BRANCH="main"
VENV_DIR="$APP_DIR/venv"
PYTHON_VERSION="python3"
REQUIREMENTS_FILE="$APP_DIR/requirements.txt"
SERVICE_NAME="car-system.service"
CONFIG_DIR="/etc/car-system"

# متغيرات النسخ الاحتياطي
BACKUP_BEFORE_UPDATE=true
AUTO_ROLLBACK=true
MAX_ROLLBACKS=3

# وظائف المساعدة
print_header() {
    echo -e "${CYAN}"
    echo "==========================================="
    echo "   نظام التحديث الآلي للسيارة الذكية"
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

print_step() {
    echo -e "${CYAN}▶ $1${NC}"
}

# إنشاء سجل التحديث
create_update_log() {
    mkdir -p "$(dirname "$UPDATE_LOG")"
    echo "=== سجل تحديث النظام ===" > "$UPDATE_LOG"
    echo "تاريخ البدء: $(date)" >> "$UPDATE_LOG"
    echo "المجلد: $APP_DIR" >> "$UPDATE_LOG"
    echo "فرع Git: $BRANCH" >> "$UPDATE_LOG"
    echo "=================================" >> "$UPDATE_LOG"
}

# إضافة مدخل للسجل
log_entry() {
    local message="$1"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo "[$timestamp] $message" | tee -a "$UPDATE_LOG"
}

# التحقق من صلاحيات المستخدم
check_privileges() {
    if [ "$EUID" -ne 0 ]; then 
        print_error "يجب تشغيل السكريبت كـ root (sudo)"
        exit 1
    fi
}

# التحقق من اتصال الإنترنت
check_internet() {
    print_step "التحقق من اتصال الإنترنت..."
    
    if ping -c 1 -W 2 8.8.8.8 &> /dev/null; then
        print_success "الاتصال بالإنترنت نشط"
        return 0
    else
        print_error "لا يوجد اتصال بالإنترنت"
        return 1
    fi
}

# النسخ الاحتياطي قبل التحديث
backup_before_update() {
    if [ "$BACKUP_BEFORE_UPDATE" = true ]; then
        print_step "جاري إنشاء نسخة احتياطية قبل التحديث..."
        
        local backup_script="$APP_DIR/scripts/backup.sh"
        
        if [ -f "$backup_script" ]; then
            "$backup_script" quick
            if [ $? -eq 0 ]; then
                print_success "تم إنشاء النسخة الاحتياطية بنجاح"
                return 0
            else
                print_warning "فشل النسخ الاحتياطي، المتابعة بدون نسخة احتياطية"
            fi
        else
            print_warning "سكريبت النسخ الاحتياطي غير موجود"
        fi
    fi
    
    return 0
}

# إيقاف الخدمات
stop_services() {
    print_step "إيقاف خدمات النظام..."
    
    # إيقاف خدمة النظام الرئيسية
    if systemctl is-active --quiet "$SERVICE_NAME"; then
        systemctl stop "$SERVICE_NAME"
        sleep 2
        
        if systemctl is-active --quiet "$SERVICE_NAME"; then
            print_error "فشل إيقاف الخدمة $SERVICE_NAME"
            return 1
        else
            print_success "تم إيقاف الخدمة $SERVICE_NAME"
        fi
    fi
    
    # إيقاف خدمات إضافية
    local additional_services=(
        "car-can.service"
        "car-obd.service"
        "car-camera.service"
    )
    
    for service in "${additional_services[@]}"; do
        if systemctl is-active --quiet "$service"; then
            systemctl stop "$service"
            print_info "تم إيقاف الخدمة $service"
        fi
    done
    
    return 0
}

# التحقق من حالة Git
check_git_status() {
    print_step "التحقق من حالة Git..."
    
    if [ ! -d "$APP_DIR/.git" ]; then
        print_error "المجلد ليس مستودع Git"
        return 1
    fi
    
    cd "$APP_DIR" || return 1
    
    # التحقق من التغييرات غير المحفوظة
    if [ -n "$(git status --porcelain)" ]; then
        print_warning "هناك تغييرات غير محفوظة في المستودع"
        git status --porcelain | while read line; do
            print_info "  $line"
        done
        
        read -p "هل تريد حفظ التغييرات؟ (نعم/لا): " save_changes
        
        if [[ "$save_changes" == "نعم" ]]; then
            git add .
            git commit -m "حفظ التغييرات قبل التحديث $(date '+%Y-%m-%d %H:%M:%S')"
            print_success "تم حفظ التغييرات"
        fi
    fi
    
    return 0
}

# جلب التحديثات من Git
fetch_updates() {
    print_step "جلب التحديثات من المستودع..."
    
    cd "$APP_DIR" || return 1
    
    # حفظ الفرع الحالي
    CURRENT_BRANCH=$(git branch --show-current)
    
    # جلب أحدث التغييرات
    if ! git fetch origin "$BRANCH"; then
        print_error "فشل جلب التحديثات من المستودع"
        return 1
    fi
    
    # التحقق من وجود تحديثات
    LOCAL_HASH=$(git rev-parse HEAD)
    REMOTE_HASH=$(git rev-parse "origin/$BRANCH")
    
    if [ "$LOCAL_HASH" = "$REMOTE_HASH" ]; then
        print_success "النظام محدث بالفعل"
        return 2
    else
        print_info "يوجد تحديثات جديدة"
        print_info "الإصدار الحالي: ${LOCAL_HASH:0:8}"
        print_info "الإصدار الجديد: ${REMOTE_HASH:0:8}"
        return 0
    fi
}

# عرض سجل التغييرات
show_changelog() {
    print_step "عرض سجل التغييرات..."
    
    cd "$APP_DIR" || return 1
    
    local current_hash=$(git rev-parse HEAD)
    local remote_hash=$(git rev-parse "origin/$BRANCH")
    
    echo ""
    echo -e "${CYAN}=== سجل التغييرات ===${NC}"
    git log --oneline --graph "$current_hash..origin/$BRANCH" 2>/dev/null || \
    git log --oneline "$current_hash..origin/$BRANCH" 2>/dev/null
    
    if [ $? -ne 0 ]; then
        print_warning "لا يمكن عرض سجل التغييرات"
    fi
    
    echo ""
}

# تطبيق التحديثات
apply_updates() {
    print_step "تطبيق التحديثات..."
    
    cd "$APP_DIR" || return 1
    
    # حفظ التغييرات المحلية
    git stash push -m "تغييرات مؤقتة قبل التحديث $(date '+%Y-%m-%d %H:%M:%S')"
    
    # تطبيق التحديثات
    if ! git pull origin "$BRANCH"; then
        print_error "فشل سحب التحديثات"
        
        # محاولة استخدام rebase
        print_info "جاري محاولة rebase..."
        if ! git pull --rebase origin "$BRANCH"; then
            print_error "فشل rebase"
            return 1
        fi
    fi
    
    print_success "تم تطبيق التحديثات بنجاح"
    
    # استعادة التغييرات المحلية
    if git stash list | grep -q "تغييرات مؤقتة قبل التحديث"; then
        print_info "جاري استعادة التغييرات المحلية..."
        git stash pop
    fi
    
    return 0
}

# تحديث المكتبات والاعتماديات
update_dependencies() {
    print_step "تحديث الاعتماديات والمكتبات..."
    
    # تحديث حزم النظام
    print_info "جاري تحديث حزم النظام..."
    apt-get update
    apt-get upgrade -y
    
    # تحديث حزم Python
    if [ -f "$REQUIREMENTS_FILE" ]; then
        print_info "جاري تحديث حزم Python..."
        
        if [ -d "$VENV_DIR" ]; then
            source "$VENV_DIR/bin/activate"
        fi
        
        pip3 install --upgrade pip
        pip3 install -r "$REQUIREMENTS_FILE" --upgrade
        
        if [ -d "$VENV_DIR" ]; then
            deactivate
        fi
        
        print_success "تم تحديث حزم Python"
    fi
    
    # تحديث حزم Node.js إذا موجودة
    local package_json="$APP_DIR/package.json"
    if [ -f "$package_json" ] && command -v npm &> /dev/null; then
        print_info "جاري تحديث حزم Node.js..."
        cd "$APP_DIR" && npm update
        print_success "تم تحديث حزم Node.js"
    fi
    
    return 0
}

# تحديث ملفات التهيئة
update_configurations() {
    print_step "تحديث ملفات التهيئة..."
    
    # نسخ ملفات التهيئة الجديدة
    local config_samples=$(find "$APP_DIR" -name "*.conf.sample" -o -name "*.config.sample")
    
    for sample in $config_samples; do
        local config_file="${sample%.sample}"
        local backup_file="$BACKUP_DIR/configs/$(basename "$config_file").backup"
        
        if [ -f "$config_file" ]; then
            # إنشاء نسخة احتياطية من الإعدادات الحالية
            cp "$config_file" "$backup_file"
            
            # دمج الإعدادات الجديدة مع القديمة
            print_info "تحديث ملف: $(basename "$config_file")"
            python3 -c "
import json
import sys

# تحميل الإعدادات القديمة
try:
    with open('$config_file', 'r') as f:
        old_config = json.load(f)
except:
    old_config = {}

# تحميل الإعدادات الجديدة
try:
    with open('$sample', 'r') as f:
        new_config = json.load(f)
except:
    new_config = {}

# دمج الإعدادات (القديمة تتفوق على الجديدة)
merged = {**new_config, **old_config}

# حفظ الإعدادات المدمجة
with open('$config_file', 'w') as f:
    json.dump(merged, f, indent=2, ensure_ascii=False)
"
        else
            # نسخ الملف الجديد إذا لم يكن موجوداً
            cp "$sample" "$config_file"
        fi
    done
    
    print_success "تم تحديث ملفات التهيئة"
}

# تحديث قاعدة البيانات
update_database() {
    print_step "تحديث قاعدة البيانات..."
    
    local migration_dir="$APP_DIR/migrations"
    
    if [ -d "$migration_dir" ]; then
        print_info "جاري تطبيق تحديثات قاعدة البيانات..."
        
        # تنفيذ سكريبتات الترحيل
        find "$migration_dir" -name "*.sql" -o -name "*.py" | sort | while read migration; do
            local migration_name=$(basename "$migration")
            
            # التحقق إذا كان الترحيل قد تم تطبيقه
            if [ ! -f "$BACKUP_DIR/migrations/$migration_name.applied" ]; then
                print_info "تطبيق ترحيل: $migration_name"
                
                case "$migration" in
                    *.sql)
                        # تنفيذ سكريبت SQL
                        if command -v sqlite3 &> /dev/null; then
                            sqlite3 "$APP_DIR/data/car-system.db" < "$migration"
                        fi
                        ;;
                    *.py)
                        # تنفيذ سكريبت Python
                        python3 "$migration"
                        ;;
                esac
                
                if [ $? -eq 0 ]; then
                    mkdir -p "$BACKUP_DIR/migrations"
                    touch "$BACKUP_DIR/migrations/$migration_name.applied"
                    print_success "تم تطبيق ترحيل: $migration_name"
                else
                    print_error "فشل تطبيق ترحيل: $migration_name"
                fi
            fi
        done
    fi
    
    return 0
}

# تحديث الأذونات
update_permissions() {
    print_step "تحديث أذونات الملفات..."
    
    # تحديث أذونات المجلدات
    find "$APP_DIR" -type d -exec chmod 755 {} \;
    
    # تحديث أذونات الملفات التنفيذية
    find "$APP_DIR" -name "*.sh" -exec chmod +x {} \;
    find "$APP_DIR" -name "*.py" -exec chmod +x {} \;
    
    # أذونات خاصة لملفات التهيئة
    if [ -d "$CONFIG_DIR" ]; then
        chmod 600 "$CONFIG_DIR"/*.conf 2>/dev/null
        chmod 600 "$CONFIG_DIR"/*.json 2>/dev/null
    fi
    
    # تحديث ملكية الملفات
    chown -R pi:pi "$APP_DIR"
    chown -R pi:pi "$LOG_DIR"
    
    print_success "تم تحديث الأذونات"
}

# تحديث ملفات systemd
update_systemd_services() {
    print_step "تحديث ملفات systemd..."
    
    local service_files=$(find "$APP_DIR" -name "*.service")
    
    for service_file in $service_files; do
        local service_name=$(basename "$service_file")
        local dest_file="/etc/systemd/system/$service_name"
        
        if [ -f "$service_file" ]; then
            # نسخ ملف الخدمة
            cp "$service_file" "$dest_file"
            
            # تحديث المسارات في ملف الخدمة
            sed -i "s|/path/to/app|$APP_DIR|g" "$dest_file"
            sed -i "s|/home/user|/home/pi|g" "$dest_file"
            
            # إعادة تحميل systemd
            systemctl daemon-reload
            
            print_info "تم تحديث خدمة: $service_name"
        fi
    done
    
    print_success "تم تحديث ملفات systemd"
}

# التحقق من صحة التحديث
validate_update() {
    print_step "التحقق من صحة التحديث..."
    
    # التحقق من الملفات الرئيسية
    local critical_files=(
        "$APP_DIR/main.py"
        "$APP_DIR/requirements.txt"
        "$APP_DIR/dashboard.js"
    )
    
    for file in "${critical_files[@]}"; do
        if [ ! -f "$file" ]; then
            print_error "الملف المهم مفقود: $(basename "$file")"
            return 1
        fi
    done
    
    # التحقق من استيراد المكتبات
    print_info "جاري التحقق من المكتبات..."
    
    if [ -d "$VENV_DIR" ]; then
        source "$VENV_DIR/bin/activate"
    fi
    
    python3 -c "
import sys
required_modules = ['flask', 'obd', 'RPi.GPIO', 'pandas']
missing = []

for module in required_modules:
    try:
        __import__(module)
    except ImportError:
        missing.append(module)

if missing:
    print(f'المكتبات الناقصة: {missing}')
    sys.exit(1)
else:
    print('جميع المكتبات متوفرة')
"
    
    if [ $? -ne 0 ]; then
        print_error "هناك مكتبات ناقصة"
        return 1
    fi
    
    if [ -d "$VENV_DIR" ]; then
        deactivate
    fi
    
    # التحقق من تكوين الخدمات
    if ! systemctl is-enabled "$SERVICE_NAME" &> /dev/null; then
        print_warning "الخدمة $SERVICE_NAME غير مفعلة"
    fi
    
    print_success "التحقق من الصحة اكتمل بنجاح"
    return 0
}

# التراجع عن التحديث
rollback_update() {
    local reason="$1"
    
    print_error "فشل التحديث: $reason"
    print_step "جاري التراجع عن التحديث..."
    
    # استعادة من النسخة الاحتياطية إذا كانت موجودة
    local latest_backup=$(ls -t "$BACKUP_DIR"/*.tar.gz 2>/dev/null | head -1)
    
    if [ -n "$latest_backup" ]; then
        print_info "جاري استعادة النسخة الاحتياطية: $(basename "$latest_backup")"
        
        # استخراج النسخة الاحتياطية
        tar -xzf "$latest_backup" -C /
        
        if [ $? -eq 0 ]; then
            print_success "تم التراجع عن التحديث بنجاح"
            return 0
        else
            print_error "فشل استعادة النسخة الاحتياطية"
        fi
    else
        print_warning "لا توجد نسخة احتياطية للتراجع"
    fi
    
    return 1
}

# تشغيل الخدمات
start_services() {
    print_step "تشغيل خدمات النظام..."
    
    # تشغيل الخدمة الرئيسية
    if systemctl start "$SERVICE_NAME"; then
        sleep 3
        
        if systemctl is-active --quiet "$SERVICE_NAME"; then
            print_success "تم تشغيل الخدمة $SERVICE_NAME"
        else
            print_error "فشل تشغيل الخدمة $SERVICE_NAME"
            return 1
        fi
    else
        print_error "فشل تشغيل الخدمة $SERVICE_NAME"
        return 1
    fi
    
    # تشغيل الخدمات الإضافية
    local additional_services=(
        "car-can.service"
        "car-obd.service"
        "car-camera.service"
    )
    
    for service in "${additional_services[@]}"; do
        if systemctl is-enabled --quiet "$service" 2>/dev/null; then
            systemctl start "$service"
            print_info "تم تشغيل الخدمة $service"
        fi
    done
    
    return 0
}

# تشغيل اختبارات النظام
run_tests() {
    print_step "تشغيل اختبارات النظام..."
    
    local test_dir="$APP_DIR/tests"
    
    if [ -d "$test_dir" ]; then
        print_info "جاري تشغيل الاختبارات..."
        
        if [ -d "$VENV_DIR" ]; then
            source "$VENV_DIR/bin/activate"
        fi
        
        # تشغيل اختبارات Python
        if python3 -m pytest "$test_dir" -v; then
            print_success "اجتازت جميع الاختبارات"
        else
            print_error "فشل بعض الاختبارات"
            return 1
        fi
        
        if [ -d "$VENV_DIR" ]; then
            deactivate
        fi
    else
        print_warning "دليل الاختبارات غير موجود، تخطي الاختبارات"
    fi
    
    return 0
}

# إنشاء تقرير التحديث
create_update_report() {
    print_step "إنشاء تقرير التحديث..."
    
    local report_file="$LOG_DIR/update-report-$(date +%Y%m%d_%H%M%S).txt"
    
    cat > "$report_file" << EOF
تقرير تحديث نظام السيارة الذكية
================================
تاريخ التحديث: $(date)
المجلد: $APP_DIR
الفرع: $BRANCH
الحالة: $1

التغييرات المطبقة:
$(tail -50 "$UPDATE_LOG")

معلومات النظام بعد التحديث:
-------------------------
$(uname -a)
$(python3 --version 2>/dev/null || echo "Python غير مثبت")
$(git --version 2>/dev/null || echo "Git غير مثبت")

إحصائيات التحديث:
----------------
وقت البدء: $(grep "تاريخ البدء" "$UPDATE_LOG" | cut -d: -f2-)
وقت الانتهاء: $(date)
مدة التحديث: $((SECONDS / 60)) دقائق و $((SECONDS % 60)) ثانية

التوصيات:
---------
1. تحقق من سجلات النظام للتأكد من عدم وجود أخطاء
2. اختبر جميع ميزات النظام
3. احفظ نسخة احتياطية بعد التأكد من عمل النظام

EOF
    
    print_success "تم إنشاء التقرير: $report_file"
}

# الدالة الرئيسية للتحديث
perform_update() {
    local start_time=$SECONDS
    
    print_header
    create_update_log
    
    log_entry "بدء عملية التحديث"
    
    # 1. التحقق من المتطلبات
    check_privileges
    check_internet || exit 1
    
    # 2. النسخ الاحتياطي
    backup_before_update
    
    # 3. إيقاف الخدمات
    if ! stop_services; then
        rollback_update "فشل إيقاف الخدمات"
        exit 1
    fi
    
    # 4. التحقق من Git
    if ! check_git_status; then
        rollback_update "مشكلة في Git"
        exit 1
    fi
    
    # 5. جلب التحديثات
    fetch_result=$(fetch_updates)
    if [ $? -eq 2 ]; then
        log_entry "النظام محدث بالفعل"
        print_success "النظام محدث بالفعل"
        start_services
        exit 0
    elif [ $? -ne 0 ]; then
        rollback_update "فشل جلب التحديثات"
        exit 1
    fi
    
    # 6. عرض التغييرات
    show_changelog
    
    # 7. تطبيق التحديثات
    if ! apply_updates; then
        rollback_update "فشل تطبيق التحديثات"
        exit 1
    fi
    
    # 8. تحديث الاعتماديات
    if ! update_dependencies; then
        rollback_update "فشل تحديث الاعتماديات"
        exit 1
    fi
    
    # 9. تحديث التهيئة
    update_configurations
    
    # 10. تحديث قاعدة البيانات
    update_database
    
    # 11. تحديث الأذونات
    update_permissions
    
    # 12. تحديث systemd
    update_systemd_services
    
    # 13. التحقق من الصحة
    if ! validate_update; then
        rollback_update "فشل التحقق من الصحة"
        exit 1
    fi
    
    # 14. تشغيل الاختبارات
    if ! run_tests; then
        rollback_update "فشل الاختبارات"
        exit 1
    fi
    
    # 15. تشغيل الخدمات
    if ! start_services; then
        rollback_update "فشل تشغيل الخدمات"
        exit 1
    fi
    
    # 16. إنشاء التقرير
    local update_time=$((SECONDS - start_time))
    log_entry "اكتمل التحديث بنجاح في $update_time ثانية"
    create_update_report "ناجح"
    
    print_success "اكتمل التحديث بنجاح في $update_time ثانية"
    print_info "تفاصيل التحديث في: $UPDATE_LOG"
}

# تحديث تفاعلي
interactive_update() {
    print_header
    
    echo "خيارات التحديث:"
    echo "1) تحديث كامل (افتراضي)"
    echo "2) تحديث سريع (الملفات فقط)"
    echo "3) تحديث المكتبات فقط"
    echo "4) التحقق من التحديثات"
    echo "5) التراجع عن آخر تحديث"
    echo "6) إلغاء"
    echo ""
    
    read -p "اختر خياراً [1-6]: " choice
    
    case $choice in
        1)
            perform_update
            ;;
        2)
            BACKUP_BEFORE_UPDATE=false
            perform_update
            ;;
        3)
            print_step "تحديث المكتبات فقط..."
            update_dependencies
            ;;
        4)
            print_step "التحقق من التحديثات..."
            fetch_updates
            show_changelog
            ;;
        5)
            print_step "التراجع عن آخر تحديث..."
            rollback_update "تراجع يدوي"
            ;;
        6)
            print_info "تم إلغاء العملية"
            exit 0
            ;;
        *)
            perform_update
            ;;
    esac
}

# تحديث تلقائي (من crontab)
auto_update() {
    print_step "بدء التحديث التلقائي..."
    
    # التحقق من اتصال الإنترنت
    if ! check_internet; then
        log_entry "لا يوجد اتصال إنترنت، تخطي التحديث"
        exit 0
    fi
    
    # التحقق من وجود تحديثات
    if [ "$(fetch_updates)" = "2" ]; then
        log_entry "لا توجد تحديثات جديدة"
        exit 0
    fi
    
    # تنفيذ التحديث
    perform_update
}

# العرض التلقائي
show_help() {
    cat << EOF
سكريبت التحديث لنظام السيارة الذكية

الاستخدام:
  $0 [خيار]

الخيارات:
  auto       - تحديث تلقائي (لـ crontab)
  interactive - تحديث تفاعلي (افتراضي)
  check      - التحقق من التحديثات فقط
  rollback   - التراجع عن آخر تحديث
  help       - عرض هذه المساعدة

الأمثلة:
  $0                    # تحديث تفاعلي
  $0 auto              # تحديث تلقائي
  $0 check             # التحقق من التحديثات
  $0 rollback          # التراجع عن التحديث

إعدادات تلقائية:
  يمكن إضافة السكريبت إلى crontab للتحديث التلقائي:
  0 3 * * * /usr/local/bin/update.sh auto > /dev/null 2>&1

تحديث يدوي:
  sudo $0              # تحديث تفاعلي
  sudo $0 interactive  # نفس الشيء

EOF
}

# الدالة الرئيسية
main() {
    local action="${1:-interactive}"
    
    case "$action" in
        "auto")
            auto_update
            ;;
        "interactive")
            interactive_update
            ;;
        "check")
            fetch_updates
            show_changelog
            ;;
        "rollback")
            rollback_update "تراجع يدوي"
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

# بدء التشغيل
main "$@"