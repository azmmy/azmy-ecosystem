"""مولد ملفات systemd الآمن (Secure Systemd Service Generator)"""
import logging
from typing import Dict, Any
from dataclasses import dataclass

@dataclass
class DeploymentConfig:
    agent_name: str
    agent_script_path: str
    working_directory: str
    user: str = "backbone-agent"
    memory_max: str = "256M"
    cpu_quota: str = "80%"
    enable_network: bool = False

class SystemdServiceGenerator:
    """يولد ملفات systemd services آمنة مع عزل صارم"""
    
    def __init__(self):
        self.logger = logging.getLogger("backbone.deployment.systemd")
    
    def generate(self, config: DeploymentConfig) -> str:
        """توليد ملف systemd service آمن"""
        network_section = "PrivateNetwork=yes" if not config.enable_network else "# PrivateNetwork=no (Network enabled)"
        
        service_content = f"""[Unit]
Description=Backbone Agent: {config.agent_name}
After=network.target

[Service]
Type=simple
User={config.user}
Group={config.user}
WorkingDirectory={config.working_directory}
ExecStart=/usr/bin/python3 {config.agent_script_path}
Restart=on-failure
RestartSec=10

# Security Hardening (Least Privilege)
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
{network_section}
ProtectKernelTunables=true
ProtectControlGroups=true
RestrictRealtime=true
RestrictSUIDSGID=true
MemoryDenyWriteExecute=true
LockPersonality=true

# Resource Limits
MemoryMax={config.memory_max}
CPUQuota={config.cpu_quota}

# Environment
EnvironmentFile=-/etc/backbone-agents/{config.agent_name}.env

[Install]
WantedBy=multi-user.target
"""
        self.logger.info(f"تم توليد ملف systemd للوكيل: {config.agent_name}")
        return service_content
    
    def generate_install_script(self, config: DeploymentConfig, service_content: str) -> str:
        """توليد سكريبت تثبيت آمن"""
        script = f"""#!/bin/bash
# سكريبت تثبيت آمن للوكيل: {config.agent_name}
set -e

echo "🔒 بدء التثبيت الآمن للوكيل: {config.agent_name}"

# 1. إنشاء المستخدم (إذا لم يكن موجوداً)
if ! id -u {config.user} >/dev/null 2>&1; then
    echo "👤 إنشاء المستخدم: {config.user}"
    sudo useradd --system --no-create-home --shell /usr/sbin/nologin {config.user}
fi

# 2. إنشاء مجلد العمل
echo "📁 إنشاء مجلد العمل: {config.working_directory}"
sudo mkdir -p {config.working_directory}
sudo chown {config.user}:{config.user} {config.working_directory}
sudo chmod 750 {config.working_directory}

# 3. نسخ ملف الوكيل
echo "📄 نسخ ملف الوكيل"
sudo cp {config.agent_script_path} {config.working_directory}/
sudo chown {config.user}:{config.user} {config.working_directory}/$(basename {config.agent_script_path})
sudo chmod 500 {config.working_directory}/$(basename {config.agent_script_path})

# 4. إنشاء مجلد التكوين
echo "⚙️ إنشاء مجلد التكوين"
sudo mkdir -p /etc/backbone-agents
sudo chown root:{config.user} /etc/backbone-agents
sudo chmod 750 /etc/backbone-agents

# 5. إنشاء ملف البيئة (إذا لم يكن موجوداً)
if [ ! -f /etc/backbone-agents/{config.agent_name}.env ]; then
    echo "🔐 إنشاء ملف البيئة الآمن"
    sudo touch /etc/backbone-agents/{config.agent_name}.env
    sudo chown root:{config.user} /etc/backbone-agents/{config.agent_name}.env
    sudo chmod 640 /etc/backbone-agents/{config.agent_name}.env
    echo "# أضف متغيرات البيئة الآمنة هنا" | sudo tee /etc/backbone-agents/{config.agent_name}.env > /dev/null
fi

# 6. تثبيت ملف systemd
echo "🔧 تثبيت ملف systemd"
sudo tee /etc/systemd/system/{config.agent_name}.service > /dev/null << 'SERVICEEOF'
{service_content}
SERVICEEOF

# 7. إعادة تحميل systemd
echo "🔄 إعادة تحميل systemd"
sudo systemctl daemon-reload

# 8. تمكين الخدمة
echo "✅ تمكين الخدمة"
sudo systemctl enable {config.agent_name}.service

echo "🎉 اكتمل التثبيت الآمن بنجاح!"
echo "📝 لتشغيل الخدمة: sudo systemctl start {config.agent_name}"
echo "📊 لمراقبة الخدمة: sudo systemctl status {config.agent_name}"
echo "📋 لعرض السجلات: sudo journalctl -u {config.agent_name} -f"
"""
        return script
