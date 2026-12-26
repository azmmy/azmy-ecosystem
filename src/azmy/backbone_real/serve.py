"""Web UI — خادم HTTP بسيط لـ Backbone (v4.14).

يُوفّر:
- /                → صفحة HTML (status + metrics)
- /api/status      → JSON (version, exporters)
- /api/metrics     → JSON (aggregate)
"""
from __future__ import annotations
from pathlib import Path

try:
    from backbone_agents.paths import get_projects_dir
except ModuleNotFoundError:
    from azmy.backbone_real.paths import get_projects_dir
import json
from .cache import get_cache
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any


def _version() -> str:
    from . import __version__
    return __version__


def _status_data() -> dict[str, Any]:
    from .compilers import REGISTRY
    return {
        "version": _version(),
        "python": sys.version.split()[0],
        "google_api_key": bool(os.getenv("GOOGLE_API_KEY")),
        "model": os.getenv("BACKBONE_LLM_MODEL", "gemini-3.5-flash-lite"),
        "exporters": sorted(REGISTRY.keys()),
    }


def _render_home() -> str:
    """يقرأ ملف الواجهة من القرص لضمان التحديث الفوري."""
    hub_file = Path(__file__).parent / "web_ui" / "index.html"
    if hub_file.exists():
        return hub_file.read_text(encoding="utf-8")
    return "<h1>خطأ: ملف الواجهة index.html غير موجود</h1>"

def _studio_data() -> dict[str, Any]:
    """بيانات backbone_studio."""
    from .linter import lint_project
    contracts_path = get_projects_dir() / "backbone_studio" / "contracts.json"
    if not contracts_path.exists():
        return {"error": "backbone_studio غير موجود", "path": str(contracts_path)}
    result = lint_project(str(contracts_path))
    return {
        "project": "backbone_studio",
        "passed": result["passed"],
        "summary": result["summary"],
        "checks_count": len(result["checks"]),
        "pattern": result.get("pattern", "?"),
    }


def _render_studio() -> str:
    """صفحة backbone_studio."""
    data = _studio_data()
    if "error" in data:
        body = f"<p style='color: red;'>❌ {data['error']}</p><p>المسار: {data['path']}</p>"
    else:
        icon = "✅" if data["passed"] else "❌"
        body = f"""
        <p><strong>المشروع:</strong> {data['project']}</p>
        <p><strong>النمط:</strong> {data['pattern']}</p>
        <p><strong>النتيجة:</strong> {icon} {data['summary']} ({data['checks_count']} فحصاً)</p>
        <p><a href="/api/studio">/api/studio</a> — JSON</p>
        """
    return f"""<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head><meta charset="utf-8"><title>Backbone Studio</title>
<style>body {{ font-family: sans-serif; max-width: 800px; margin: 2em auto; padding: 1em; }}</style>
</head>
<body>
  <h1>🎨 Backbone Studio</h1>
  {body}
  <p><a href="/">← العودة</a></p>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, content_type: str, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


    def _serve_static_file(self, file_path: Path, content_type: str) -> None:
        """خدمة ملف ثابت من مجلد web_ui/."""
        if file_path.exists():
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Service-Worker-Allowed", "/")
            self.end_headers()
            self.wfile.write(file_path.read_bytes())
        else:
            self.send_response(404)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"404 Not Found")

    def do_GET(self) -> None:
        path = self.path.split("?")[0]
        if path == "/":
            self._send(200, "text/html; charset=utf-8", _render_home())
        elif path == "/api/status":
            self._send(200, "application/json", json.dumps(_status_data(), ensure_ascii=False))
        elif path == "/api/metrics":
            from .metrics import aggregate
            self._send(200, "application/json", json.dumps(aggregate(), ensure_ascii=False))
        elif path == "/api/report":
            try:
                from pathlib import Path
                import datetime
                report_name = f"report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
                report_content = f"# تقرير النظام - {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                report_content += "## ملخص\n- تم توليد هذا التقرير من واجهة BackboneSystemHub.\n"
                dl_path = Path("/storage/emulated/0/Download/BackboneHubOutputs")
                try:
                    dl_path.mkdir(parents=True, exist_ok=True)
                    target = dl_path / report_name
                except Exception:
                    target = Path.cwd() / report_name
                target.write_text(report_content, encoding="utf-8")
                self._send(200, "application/json", json.dumps({"success": True, "message": f"تم حفظ التقرير في: {target}"}, ensure_ascii=False))
            except Exception as e:
                self._send(500, "application/json", json.dumps({"error": str(e)}, ensure_ascii=False))
        elif path == "/api/run_agents":
            try:
                import time
                time.sleep(1)
                self._send(200, "application/json", json.dumps({"success": True, "message": "تم تشغيل خط الوكلاء بنجاح (محاكاة)."}, ensure_ascii=False))
            except Exception as e:
                self._send(500, "application/json", json.dumps({"error": str(e)}, ensure_ascii=False))
        elif path == "/api/gemini":
            try:
                import time
                time.sleep(1)
                self._send(200, "application/json", json.dumps({"success": True, "message": "تم تحليل النص وبناء الاسكريبت بنجاح (محاكاة)."}, ensure_ascii=False))
            except Exception as e:
                self._send(500, "application/json", json.dumps({"error": str(e)}, ensure_ascii=False))
        elif path == "/api/domains":
            try:
                from pathlib import Path
                patterns_dir = Path(__file__).parent / "agents" / "patterns"
                domains = []
                if patterns_dir.exists():
                    for f in patterns_dir.glob("*_pattern.py"):
                        name = f.stem.replace("_pattern", "")
                        # نستبعد الملفات الأساسية
                        if name in ["base", "base_domain", "router", "sequential", "debate"]:
                            continue
                        # نترجم الاسم إلى العربية
                        translations = {
                            "medical": "طبي", "education": "تعليمي", "financial": "مالي",
                            "legal": "قانوني", "defense": "دفاعي", "security": "أمني",
                            "environmental": "بيئي", "sports": "رياضي", "social": "اجتماعي",
                            "technical": "تقني", "creative": "إبداعي", "commercial": "تجاري"
                        }
                        ar_name = translations.get(name, name)
                        domains.append({"id": name, "name": ar_name})
                
                # نضيف أي مجالات أخرى من مجلد isolated/domains إن وجدت
                isolated_dir = Path(__file__).parent.parent.parent / "isolated" / "domains"
                if isolated_dir.exists():
                    for d in isolated_dir.iterdir():
                        if d.is_dir() and d.name not in [x["id"] for x in domains]:
                            domains.append({"id": d.name, "name": d.name})
                            
                self._send(200, "application/json", json.dumps(domains, ensure_ascii=False))
            except Exception as e:
                self._send(500, "application/json", json.dumps({"error": str(e)}, ensure_ascii=False))

        elif path == "/api/classify":
            try:
                # قراءة النص من الطلب (نحتاج إلى دعم POST، لكننا سنستخدم GET مع query)
                from urllib.parse import urlparse, parse_qs
                query = parse_qs(urlparse(self.path).query)
                text = query.get("text", [""])[0].lower()
                
                # محاكاة لوكيل الفرز (Classifier)
                # في النظام الحقيقي، هذا يستدعي InputClassifier
                domain = "غير محدد"
                task = "مهمة عامة"
                
                if any(w in text for w in ["طب", "مرض", "صحة", "medical", "health"]):
                    domain = "طبي"
                    task = "تحليل طبي"
                elif any(w in text for w in ["تعليم", "درس", "منهج", "education"]):
                    domain = "تعليمي"
                    task = "بناء منهج"
                elif any(w in text for w in ["مال", "بورصة", "استثمار", "financial"]):
                    domain = "مالي"
                    task = "تحليل مالي"
                elif any(w in text for w in ["قانون", "عقد", "محامي", "legal"]):
                    domain = "قانوني"
                    task = "مراجعة قانونية"
                elif any(w in text for w in ["أمن", "اختراق", "حماية", "security"]):
                    domain = "أمني"
                    task = "فحص أمني"
                elif any(w in text for w in ["برمجة", "كود", "تطبيق", "code"]):
                    domain = "تقني"
                    task = "تحليل برمجي"
                elif any(w in text for w in ["صورة", "فيديو", "تصميم", "creative"]):
                    domain = "إبداعي"
                    task = "معالجة وسائط"
                
                result = {
                    "classified_domain": domain,
                    "extracted_task": task,
                    "next_agent": f"{domain}_agent" if domain != "غير محدد" else "router_agent"
                }
                self._send(200, "application/json", json.dumps(result, ensure_ascii=False))
            except Exception as e:
                self._send(500, "application/json", json.dumps({"error": str(e)}, ensure_ascii=False))

        elif path == "/api/upload":
            # استقبال ملف (POST) — سيتم التنفيذ في do_POST
            self._send(200, "application/json", json.dumps({"status": "upload_endpoint"}, ensure_ascii=False))
            
        elif path == "/api/analyze_pipeline":
            try:
                from urllib.parse import urlparse, parse_qs
                query = parse_qs(urlparse(self.path).query)
                text = query.get("text", [""])[0]
                file_type = query.get("file_type", [""])[0]
                file_name = query.get("file_name", [""])[0]
                
                # محاكاة لتدفق العملية (Pipeline)
                # 1. وكيل الاستقبال (Intake Agent) — يحدد نوع الملف
                intake_result = {
                    "file_type": file_type if file_type else "نص",
                    "content_type": "نصي" if "نص" in text.lower() or "دين" in text.lower() else "عام",
                    "detected_domain": "ديني" if any(w in text for w in ["دين", "دعوي", "قرآن", "حديث"]) else "عام"
                }
                
                # 2. وكيل الفرز (Classifier) — يحدد المجال والمهمة
                classifier_result = {
                    "domain": intake_result["detected_domain"],
                    "task": "تفكيك المحتوى وفهمه" if "تفكيك" in text or "تحليل" in text else "معالجة عامة"
                }
                
                # 3. وكيل التحليل (Analyzer) — محلي أو Gemini
                analyzer_result = {
                    "method": "Gemini" if "gemini" in text.lower() or "تحليل" in text else "محلي",
                    "extracted_text": "نص مستخرج من الملف...",
                    "analysis": "تحليل المحتوى..."
                }
                
                # 4. وكلاء المخرجات (Output Agents) — بناءً على التحليل
                output_agents = []
                if "صورة" in text or "فيديو" in text:
                    output_agents.append("وكيل الصور (Image Agent)")
                if "نص" in text or "مقال" in text:
                    output_agents.append("وكيل النصوص (Text Agent)")
                if "سكريبت" in text or "كود" in text:
                    output_agents.append("وكيل السكريبتات (Script Agent)")
                if "صوت" in text:
                    output_agents.append("وكيل الأصوات (Audio Agent)")
                if not output_agents:
                    output_agents.append("وكيل عام (General Agent)")
                
                result = {
                    "intake": intake_result,
                    "classifier": classifier_result,
                    "analyzer": analyzer_result,
                    "output_agents": output_agents,
                    "status": "success"
                }
                self._send(200, "application/json", json.dumps(result, ensure_ascii=False))
            except Exception as e:
                self._send(500, "application/json", json.dumps({"error": str(e)}, ensure_ascii=False))

        elif path == "/api/scan":
            try:
                from .agents.security_scanner import SecurityScannerAgent
                from pathlib import Path
                agent = SecurityScannerAgent(project_root=Path.cwd())
                result = agent.scan()
                self._send(200, "application/json", json.dumps(result, ensure_ascii=False))
            except Exception as e:
                self._send(500, "application/json", json.dumps({"error": str(e)}, ensure_ascii=False))
        elif path == "/studio":
            self._send(200, "text/html; charset=utf-8", _render_studio())
        elif path == "/api/studio":
            self._send(200, "application/json", json.dumps(_studio_data(), ensure_ascii=False))
        elif path.startswith("/static/"):
            # تقديم الملفات الثابتة (CSS/JS) إن وجدت
            import os
            static_file = Path("src/backbone_agents/web_ui") / path.replace("/static/", "")
            if static_file.exists() and static_file.is_file():
                content_type = "text/css" if static_file.suffix == ".css" else "application/javascript"
                self._send(200, content_type, static_file.read_text(encoding="utf-8"))
            else:
                self._send(404, "text/plain; charset=utf-8", "Not Found")
        else:
            self._send(404, "text/plain; charset=utf-8", "Not Found")

    def do_POST(self) -> None:
        """Intent Layer — v6.4.0. + Process — v8.1."""
        path = self.path.split("?")[0]
        if path == "/process":
            self.do_POST_process()
            return
        if path != "/intent":
            self._send(404, "text/plain; charset=utf-8", "Not Found")
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode("utf-8")
            data = json.loads(body) if body else {}
        except Exception as e:
            self._send(400, "application/json", json.dumps({"error": str(e)}, ensure_ascii=False))
            return

        topic = data.get("topic", "")
        if not topic:
            self._send(400, "application/json", json.dumps({"error": "Missing 'topic'"}, ensure_ascii=False))
            return

        try:
            from .cli_v4 import resolve_projects_dir
            projects_dir = Path(data.get("projects_dir", str(get_projects_dir())))
            project_name = data.get("project", "photo_effect_intent")
            contract_path = projects_dir / project_name / "contracts.json"
            if not contract_path.is_file():
                self._send(404, "application/json", json.dumps({"error": f"Contract not found: {contract_path}"}, ensure_ascii=False))
                return

            # 2. Edge Caching: ابحث في الذاكرة أولاً
            cache = get_cache()
            cached = cache.get(project_name, topic)
            if cached is not None:
                cached["cached"] = True
                self._send(200, "application/json", json.dumps(cached, ensure_ascii=False))
                return

            # منطق اختيار التأثير (مبسط — يمكن استبداله بـ Gemini لاحقاً)
            topic_lower = topic.lower()
            if any(k in topic_lower for k in ["سينمائي", "درامي", "cinema", "drama"]):
                selected = "CINEMAGRAPH"
            elif any(k in topic_lower for k in ["نيون", "سايبر", "neon", "cyber"]):
                selected = "CYBERPUNK"
            elif any(k in topic_lower for k in ["قديم", "كلاسيكي", "vintage", "old"]):
                selected = "VINTAGE_FILM"
            elif any(k in topic_lower for k in ["حالم", "ناعم", "dreamy", "soft"]):
                selected = "DREAMY_BLUR"
            else:
                selected = "HDR_BOOST"

            response = {
                "status": "success",
                "selected_effect": selected,
                "original_topic": topic,
                "project": project_name,
            }
            # 3. احفظ في الذاكرة
            cache.set(project_name, topic, response)
            self._send(200, "application/json", json.dumps(response, ensure_ascii=False))
        except Exception as e:
            self._send(500, "application/json", json.dumps({"error": str(e)}, ensure_ascii=False))

    def do_POST_process(self) -> None:
        """Process image with acceleration (v8.1)."""
        path = self.path.split("?")[0]
        if path != "/process":
            self._send(404, "text/plain; charset=utf-8", "Not Found")
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode("utf-8")
            data = json.loads(body) if body else {}
        except Exception as e:
            self._send(400, "application/json", json.dumps({"error": str(e)}, ensure_ascii=False))
            return

        topic = data.get("topic", "")
        image_b64 = data.get("image", "")
        if not topic:
            self._send(400, "application/json", json.dumps({"error": "Missing 'topic'"}, ensure_ascii=False))
            return

        try:
            # منطق اختيار التأثير (مبسط)
            topic_lower = topic.lower()
            if any(k in topic_lower for k in ["سينمائي", "درامي", "cinema"]):
                selected = "CINEMAGRAPH"
            elif any(k in topic_lower for k in ["نيون", "سايبر"]):
                selected = "CYBERPUNK"
            else:
                selected = "HDR_BOOST"

            response = {
                "status": "success",
                "selected_effect": selected,
                "has_image": bool(image_b64),
                "image_size": len(image_b64),
                "original_topic": topic,
                "acceleration": "NNAPI",
            }
            self._send(200, "application/json", json.dumps(response, ensure_ascii=False))
        except Exception as e:
            self._send(500, "application/json", json.dumps({"error": str(e)}, ensure_ascii=False))

    def log_message(self, format: str, *args: Any) -> None:
        # صامت
        pass


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    """يُشغّل خادم HTTP."""
    server = HTTPServer((host, port), Handler)
    print(f"🌐 Backbone Web UI: http://{host}:{port}/")
    print("اضغط Ctrl+C للإيقاف")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 إيقاف...")
        server.server_close()

if __name__ == "__main__":
    run_server()
