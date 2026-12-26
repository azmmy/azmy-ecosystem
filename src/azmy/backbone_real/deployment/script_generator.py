"""مولد سكريبتات النشر البسيطة (Simple Script Generator)"""
import logging
from typing import Dict
from dataclasses import dataclass

@dataclass
class SimpleDeploymentConfig:
    agent_name: str
    agent_script_path: str
    working_directory: str

class SimpleScriptGenerator:
    """يولد سكريبتات تشغيل بسيطة للبيئات غير المدعومة من systemd"""
    
    def __init__(self):
        self.logger = logging.getLogger("backbone.deployment.script")
    
    def generate_run_script(self, config: SimpleDeploymentConfig) -> str:
        """توليد سكريبت تشغيل آمن"""
        script = f"""#!/bin/bash
# سكريبت تشغيل آمن للوكيل: {config.agent_name}
set -e

SCRIPT_DIR="$(cd "$(dirname "${{BASH_SOURCE[0]}}")" && pwd)"
AGENT_PATH="{config.agent_script_path}"
WORK_DIR="{config.working_directory}"
LOG_FILE="$WORK_DIR/{config.agent_name}.log"
PID_FILE="$WORK_DIR/{config.agent_name}.pid"

echo "🚀 بدء تشغيل الوكيل: {config.agent_name}"

# التحقق من وجود ملف الوكيل
if [ ! -f "$AGENT_PATH" ]; then
    echo "❌ خطأ: ملف الوكيل غير موجود: $AGENT_PATH"
    exit 1
fi

# إنشاء مجلد العمل إذا لم يكن موجوداً
mkdir -p "$WORK_DIR"

# التحقق من عدم وجود عملية سابقة
if [ -f "$PID_FILE" ]; then
    OLD_PID=$(cat "$PID_FILE")
    if ps -p "$OLD_PID" > /dev/null; then
        echo "⚠️ الوكيل يعمل بالفعل (PID: $OLD_PID)"
        echo "💡 لإيقافه: kill $OLD_PID"
        exit 1
    else
        echo "🧹 تنظيف ملف PID قديم"
        rm -f "$PID_FILE"
    fi
fi

# تشغيل الوكيل في الخلفية
echo "📝 بدء التسجيل في: $LOG_FILE"
nohup python3 "$AGENT_PATH" > "$LOG_FILE" 2>&1 &
AGENT_PID=$!

# حفظ PID
echo "$AGENT_PID" > "$PID_FILE"

echo "✅ تم تشغيل الوكيل بنجاح (PID: $AGENT_PID)"
echo "📋 لعرض السجلات: tail -f $LOG_FILE"
echo "🛑 لإيقاف الوكيل: kill $AGENT_PID"
"""
        return script
    
    def generate_stop_script(self, config: SimpleDeploymentConfig) -> str:
        """توليد سكريبت إيقاف آمن"""
        script = f"""#!/bin/bash
# سكريبت إيقاف آمن للوكيل: {config.agent_name}
set -e

WORK_DIR="{config.working_directory}"
PID_FILE="$WORK_DIR/{config.agent_name}.pid"

echo "🛑 إيقاف الوكيل: {config.agent_name}"

if [ ! -f "$PID_FILE" ]; then
    echo "⚠️ الوكيل لا يعمل (ملف PID غير موجود)"
    exit 0
fi

PID=$(cat "$PID_FILE")

if ps -p "$PID" > /dev/null; then
    echo "📤 إرسال إشارة الإيقاف (PID: $PID)"
    kill "$PID"
    
    # انتظار حتى يتوقف
    for i in {{1..10}}; do
        if ! ps -p "$PID" > /dev/null; then
            echo "✅ تم إيقاف الوكيل بنجاح"
            rm -f "$PID_FILE"
            exit 0
        fi
        sleep 1
    done
    
    echo "⚠️ الوكيل لم يتوقف، إرسال إشارة强制"
    kill -9 "$PID"
    rm -f "$PID_FILE"
    echo "✅ تم إيقاف الوكيل بالقوة"
else
    echo "⚠️ العملية غير موجودة، تنظيف ملف PID"
    rm -f "$PID_FILE"
fi
"""
        return script
