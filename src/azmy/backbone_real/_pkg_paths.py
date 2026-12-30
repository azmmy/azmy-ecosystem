from __future__ import annotations

import importlib
import importlib.util
from pathlib import Path
from types import ModuleType


def resolve_backbone_pkg_root() -> str:
    """يعيد جذر الحزمة المناسب لإضافته إلى PYTHONPATH

    في عمليات الـ subprocess.
    """
    prefix = resolve_backbone_prefix()
    if prefix == "backbone_agents":
        import backbone_agents
        return str(Path(backbone_agents.__file__).resolve().parent.parent)
    import azmy.backbone_real as _backbone_real
    return str(Path(_backbone_real.__file__).resolve().parents[2])


def resolve_backbone_prefix() -> str:
    """يعيد بادئة الحزمة المتاحة فعلياً في البيئة الحالية."""
    if importlib.util.find_spec("backbone_agents") is not None:
        return "backbone_agents"
    return "azmy.backbone_real"


def import_backbone_module(suffix: str) -> ModuleType:
    """يستورد وحدة فرعية مع fallback آمن.

    مثال: 'agents.specialists.vision_agent'.
    """
    clean_suffix = suffix.lstrip(".")
    prefix = resolve_backbone_prefix()
    try:
        return importlib.import_module(f"{prefix}.{clean_suffix}")
    except ModuleNotFoundError:
        alt = (
            "azmy.backbone_real"
            if prefix == "backbone_agents"
            else "backbone_agents"
        )
        return importlib.import_module(f"{alt}.{clean_suffix}")


def resolve_specialists_dir(project_root: Path | None = None) -> Path:
    """يحل مسار مجلد المتخصصين دون الاعتماد على مسار ثابت قديم."""
    if project_root is not None:
        prefix = resolve_backbone_prefix()
        primary = (
            project_root / "src" / "backbone_agents" / "agents" / "specialists"
            if prefix == "backbone_agents"
            else (
                project_root / "src" / "azmy" / "backbone_real"
                / "agents" / "specialists"
            )
        )
        fallback = (
            project_root / "src" / "azmy" / "backbone_real"
            / "agents" / "specialists"
            if prefix == "backbone_agents"
            else (
                project_root / "src" / "backbone_agents"
                / "agents" / "specialists"
            )
        )
        if primary.parent.exists():
            return primary
        if fallback.parent.exists():
            return fallback
        return primary
    return Path(__file__).resolve().parent / "agents" / "specialists"
