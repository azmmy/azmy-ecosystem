"""تشغيل وكيل مُولَّد عبر bba run — يرسل POST للـ serve المشترك."""
from __future__ import annotations
import json
import re
import urllib.request
from pathlib import Path


def _to_snake(name: str) -> str:
    return re.sub(r'(?<!^)(?=[A-Z])', '_', name).lower().strip()


def cmd_run(agent_name: str, api_url: str = "http://127.0.0.1:8000",
            token: str = None, input_data: str = "{}", task: str = "analyze") -> int:
    snake = _to_snake(agent_name)
    module = f"backbone_agents.agents.specialists.{snake}"

    # قراءة token من serve.token إن لم يُعطَ
    if token is None:
        tf = Path("serve.token")
        if tf.exists():
            token = tf.read_text(encoding="utf-8").strip()

    if not token:
        print("❌ لا token. شغّل `./bba serve` أولاً أو مرّر --token")
        return 1

    # 1. تسجيل الوكيل عبر POST /api/v1/register
    reg_payload = json.dumps({
        "addon_id": snake,
        "kernel_id": "kernel.runtime",
        "capabilities": ["read_context"],
        "module": module,
        "class_name": agent_name,
        "method": "process",
    }).encode("utf-8")
    req = urllib.request.Request(f"{api_url}/api/v1/register", data=reg_payload,
                                 headers={"Authorization": f"Bearer {token}",
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            reg = json.loads(resp.read())
        if reg.get("status") != "registered":
            print(f"⚠️  register: {reg}")
    except Exception as e:
        print(f"❌ register فشل (هل serve يعمل؟): {e}")
        return 1

    # 2. تنفيذ عبر POST /api/v1/execute
    try:
        parsed_input = json.loads(input_data)
    except Exception:
        parsed_input = input_data
    exec_payload = json.dumps({
        "addon_id": snake,
        "kernel_id": "kernel.runtime",
        "payload": {"input": parsed_input, "task": task},
    }).encode("utf-8")
    req2 = urllib.request.Request(f"{api_url}/api/v1/execute", data=exec_payload,
                                  headers={"Authorization": f"Bearer {token}",
                                           "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req2, timeout=10) as resp:
            out = json.loads(resp.read())
    except Exception as e:
        print(f"❌ execute فشل: {e}")
        return 1

    print(f"\n✅ Ran agent '{agent_name}' on kernel.runtime")
    print(f"📥 input:  {parsed_input}")
    print(f"📤 result: {json.dumps(out.get('result'), ensure_ascii=False, default=str)}")
    print(f"📡 events: {out.get('events')}")
    print(f"🔗 افتح Dashboard لرؤية المهمة: http://127.0.0.1:8080")
    return 0
