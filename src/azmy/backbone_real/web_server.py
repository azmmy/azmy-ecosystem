"""Web Server for Backbone Intent Layer (v3.13.0).

Provides a simple HTTP API to run an agent and return the result.
Designed for integration with Android/iOS apps (e.g., PhotoEffect).
"""
from __future__ import annotations

import os
import json
from pathlib import Path
from flask import Flask, request, jsonify

# ملاحظة: هذا يتطلب تثبيت flask (pip install flask)
try:
    from flask import Flask, request, jsonify
except ImportError:
    raise ImportError("Please install flask: pip install flask")

from .ir.analyze import analyze
from .crypto import verify_contract

app = Flask(__name__)

@app.route("/intent", methods=["POST"])
def handle_intent():
    """Receive a user request and return the selected effect."""
    data = request.get_json()
    if not data or "topic" not in data:
        return jsonify({"error": "Missing 'topic' field"}), 400

    # --- Phase 3 Security: Cryptographic Verification ---
    pub_key = os.getenv("BACKBONE_PUBLIC_KEY")
    if pub_key:
        signature = data.get("signature")
        if not signature:
            return jsonify({"error": "Missing signature"}), 401
        if not verify_contract(data, signature, pub_key):
            return jsonify({"error": "Invalid signature (tampering detected)"}), 401
    # ---------------------------------------------------
    
    topic = data["topic"]
    projects_dir = Path(data.get("projects_dir", "~/backbone-examples")).expanduser()
    project_name = data.get("project", "photo_effect_intent")
    
    contract_path = projects_dir / project_name / "contracts.json"
    if not contract_path.is_file():
        return jsonify({"error": f"Contract not found: {contract_path}"}), 404
    
    try:
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        # هنا يمكن استدعاء الوكيل الحقيقي (Gemini) عبر cmd_run
        # لكن للتبسيط، سنعيد نتيجة تجريبية بناءً على الكلمات المفتاحية
        # في الإصدار الكامل، سنستدعي client.models.generate_content
        
        # محاكاة رد الوكيل (للتجربة السريعة)
        if "سينمائي" in topic or "درامي" in topic:
            effect = "CINEMAGRAPH"
        elif "نيون" in topic or "سايبر" in topic:
            effect = "CYBERPUNK"
        elif "قديم" in topic or "كلاسيكي" in topic:
            effect = "VINTAGE_FILM"
        else:
            effect = "HDR_BOOST"
        
        return jsonify({
            "status": "success",
            "selected_effect": effect,
            "original_topic": topic
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def run_server(host="127.0.0.1", port=5000):
    """Run the Flask server."""
    app.run(host=host, port=port, debug=False)
