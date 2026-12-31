"""Ready-made contracts (router, debate, sequential).

Usage:
    from backbone_agents.templates import get_template
    data = get_template("router")   # returns dict
"""
from __future__ import annotations

import json
from pathlib import Path

__all__ = ["TEMPLATES", "get_template"]

TEMPLATES = (
    "router",
    "debate",
    "sequential",
    "vision_pipeline",
    "vision_accelerated",
    "surveillance",
    "ecommerce_router",
    "telecom_router",
    "debate_project",
    "photo_effect_sequential",
    "photo_effect_debate",
)

_TEMPLATE_DIR = Path(__file__).parent


def get_template(name: str) -> dict:
    """Load a template contract by name."""
    if name not in TEMPLATES:
        raise ValueError(f"Unknown template '{name}'. Available: {TEMPLATES}")
    # 1. ابحث في templates/ مباشرة
    path = _TEMPLATE_DIR / f"{name}.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    # 2. ابحث في templates/applications/
    path = _TEMPLATE_DIR / "applications" / f"{name}.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    # 3. ابحث في templates/patterns/
    path = _TEMPLATE_DIR / "patterns" / f"{name}.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    raise FileNotFoundError(f"القالب '{name}' غير موجود في templates/ أو applications/ أو patterns/")
