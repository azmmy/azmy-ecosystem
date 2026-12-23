"""Tests for azmy-web — Flask test_client, no live server."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("flask")  # skip in environments without Flask

_REPO_ROOT = Path(__file__).resolve().parents[2]
_WEB_DIR = _REPO_ROOT / "azmy-web"


@pytest.fixture
def client():
    if not (_WEB_DIR / "app.py").is_file():
        pytest.skip("azmy-web/app.py missing")
    sys.path.insert(0, str(_WEB_DIR))
    try:
        from app import app  # type: ignore
    finally:
        sys.path.pop(0)
    app.config["TESTING"] = True
    return app.test_client()


def test_index_returns_html_with_manifest_link(client):
    r = client.get("/")
    assert r.status_code == 200
    body = r.data
    assert b"AZMY" in body
    assert b'<link rel="manifest" href="/manifest.json">' in body


def test_api_stats_shape(client):
    r = client.get("/api/stats")
    # 200 if docs/backbone_stats.json present; 503 otherwise (both valid)
    assert r.status_code in (200, 503)
    body = r.get_json()
    assert isinstance(body, dict) and "ok" in body
    if r.status_code == 200:
        assert body["ok"] is True
        data = body["data"]
        assert isinstance(data, dict)
        assert "compilers" in data
        assert isinstance(data["compilers"], list)


def test_manifest_content_type_and_required_keys(client):
    r = client.get("/manifest.json")
    assert r.status_code == 200
    assert "application/manifest+json" in r.headers.get("Content-Type", "")
    j = json.loads(r.data)
    for key in ("name", "short_name", "start_url", "display", "icons"):
        assert key in j, f"manifest must include '{key}'"
    assert j["display"] in ("standalone", "fullscreen", "minimal-ui")


def test_manifest_icons_include_192_and_512(client):
    r = client.get("/manifest.json")
    j = json.loads(r.data)
    sizes = {i.get("sizes") for i in j["icons"]}
    assert "192x192" in sizes, "PWA requires 192x192 icon"
    assert "512x512" in sizes, "PWA requires 512x512 icon"


def test_service_worker_has_fetch_handler(client):
    """Chrome installability REQUIRES a fetch handler in the SW."""
    r = client.get("/sw.js")
    assert r.status_code == 200
    assert "javascript" in r.headers.get("Content-Type", "").lower()
    body = r.data.decode("utf-8")
    assert "addEventListener" in body
    normalized = body.replace("'", '"')
    assert (
        'addEventListener("fetch"' in normalized
    ), "fetch handler MISSING — PWA will NOT be installable on Chrome"


def test_service_worker_scope_header(client):
    r = client.get("/sw.js")
    assert r.headers.get("Service-Worker-Allowed") == "/"
    assert r.headers.get("Cache-Control") == "no-cache"


def test_icons_serve_with_correct_mime(client):
    for name in ("icon-192.png", "icon-512.png"):
        r = client.get(f"/static/icons/{name}")
        assert r.status_code == 200, f"{name} missing"
        assert r.mimetype == "image/png"
        assert len(r.data) > 100, f"{name} appears empty"
