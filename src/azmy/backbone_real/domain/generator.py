"""Domain Generator — v8.7 (Universal Domains).

Uses Gemini to generate a full Backbone contract from a text description.

Usage:
    from backbone_agents.domain.generator import generate_contract
    contract = generate_contract("medical_triage", "فرز مرضى الطوارئ", "sequential")
"""
from __future__ import annotations
import json
import os
import re


SYSTEM_PROMPT = """أنت مهندس عقود Backbone خبير. مهمتك إنشاء عقد JSON كامل من وصف نصي.

يجب أن يحتوي العقد على:
1. project_metadata: {name, version: "1.0.0", selected_pattern, description}
2. agents: 3-5 وكلاء، كل وكيل يحتوي:
   - role_id (string، فريد)
   - identity (string، يصف دور الوكيل)
   - in_scope (list[string])
   - out_of_scope (list[string])
   - temperature (float، 0.0-1.0)
3. edges: حواف بين الوكلاء [{from, to}]
4. artifact_flow: [{producer, artifact, consumed_by}]
5. escalation: {human_escalator: null, fallback_state: "SAFE_MODE"}
6. execution_mode: {primary: "local_edge", fallback: "cloud_if_available", offline_strict: true}

أعد JSON فقط، بدون شرح، بدون markdown code fences."""


def generate_contract(name: str, description: str, pattern: str = "sequential") -> dict:
    """Generate a contract from text description using Gemini.

    Args:
        name: اسم المشروع (e.g., "medical_triage")
        description: وصف المجال
        pattern: "router" | "sequential" | "debate"

    Returns:
        dict: العقد المولد (JSON-compatible)
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY غير مضبوط")

    import requests

    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "x-goog-api-key": api_key,
    }

    user_prompt = f"""أنشئ عقد Backbone للمجال التالي:

- الاسم: {name}
- الوصف: {description}
- النمط: {pattern}

أعد JSON فقط."""

    payload = {
        "contents": [
            {"role": "user", "parts": [{"text": SYSTEM_PROMPT + "\n\n" + user_prompt}]}
        ]
    }
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    r = requests.post(url, data=body, headers=headers, timeout=60)
    r.raise_for_status()
    data = r.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]

    # تنظيف: إزالة markdown fences إذا وُجدت
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    return json.loads(text)
