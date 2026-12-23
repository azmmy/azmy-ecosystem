"""azmy-web — Flask PWA server for AZMY Ecosystem.

Serves:
    GET /             → index.html (Arabic RTL)
    GET /api/stats    → docs/backbone_stats.json (real data, no backbone import)
    GET /manifest.json → PWA manifest (installability)
    GET /sw.js        → service worker (fetch handler = installability gate)
    GET /static/...   → static assets

⚠️  No import from azmy.backbone_real — works in CI without backbone.
⚠️  Rule 2: "installable" claim requires real Android Chrome test, not just this passing.
"""

from __future__ import annotations

import json
from pathlib import Path

from flask import Flask, jsonify, render_template, send_from_directory

_APP_DIR = Path(__file__).parent
_STATS_PATH = _APP_DIR.parent / "docs" / "backbone_stats.json"

app = Flask(
    __name__,
    static_folder=str(_APP_DIR / "static"),
    static_url_path="/static",
    template_folder=str(_APP_DIR / "templates"),
)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/stats")
def api_stats():
    if not _STATS_PATH.is_file():
        return (
            jsonify({"ok": False, "error": "docs/backbone_stats.json missing"}),
            503,
        )
    try:
        data = json.loads(_STATS_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        return jsonify({"ok": False, "error": f"{type(e).__name__}: {e}"}), 500
    return jsonify({"ok": True, "data": data})


@app.route("/manifest.json")
def manifest():
    return send_from_directory(
        _APP_DIR / "static",
        "manifest.json",
        mimetype="application/manifest+json",
    )


@app.route("/sw.js")
def service_worker():
    resp = send_from_directory(
        _APP_DIR / "static",
        "sw.js",
        mimetype="application/javascript",
    )
    resp.headers["Service-Worker-Allowed"] = "/"
    resp.headers["Cache-Control"] = "no-cache"
    return resp


def main() -> None:
    app.run(host="127.0.0.1", port=5000, debug=False)


if __name__ == "__main__":
    main()
