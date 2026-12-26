"""Live capability detection for Backbone (no hardcoded counts)."""

from __future__ import annotations

import importlib.util
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

_EXCLUDED = {"__init__", "base"}
_MODULE_KEYS = (
    "compilers",
    "framework_adapters",
    "hardware_compilers",
    "multimodal_compilers",
    "workflow_compiler",
    "workflow_engine",
    "llm_integration",
    "multi_agent",
    "negotiation",
    "orchestration",
    "distributed",
    "reverse_engine",
    "learning",
)

_WRAPPER_TO_BACKBONE: dict[str, list[str]] = {
    "delegation": ["orchestration"],
    "swarms": ["negotiation"],
    "messaging": ["distributed"],
    "workflow": ["workflow_engine"],
    "llm_integration": ["llm_integration"],
    "learning": ["learning"],
    "compilers": ["compilers", "framework_adapters"],
    "hardware_compilers": ["hardware_compilers"],
    "multimodal_compilers": ["multimodal_compilers"],
    "workflow_compiler": ["workflow_compiler"],
    "multi_agent": ["multi_agent"],
    "reverse_engine": ["reverse_engine"],
}


@dataclass(frozen=True)
class Capabilities:
    found: bool
    root: str | None
    source: str
    compilers: list[str] = field(default_factory=list)
    framework_adapters: list[str] = field(default_factory=list)
    specialists: list[str] = field(default_factory=list)
    kernels: list[str] = field(default_factory=list)
    modules: dict[str, bool] = field(default_factory=dict)
    wrapped_modules: list[str] = field(default_factory=list)
    wrapped_backbone_modules: list[str] = field(default_factory=list)
    unwrapped_backbone_modules: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _detect_root() -> tuple[Path | None, str]:
    env = os.environ.get("BACKBONE_PATH")
    if env:
        p = Path(env)
        if p.is_dir():
            return p.resolve(), "env"
    try:
        spec = importlib.util.find_spec("azmy.backbone_real")
    except (ImportError, ValueError):
        spec = None
    if spec and spec.submodule_search_locations:
        loc = Path(next(iter(spec.submodule_search_locations)))
        if loc.is_dir():
            return loc.resolve(), "symlink"
    return None, "none"


def _package_dir(root: Path) -> Path | None:
    if (root / "compilers").is_dir():
        return root
    cand = root / "src" / "backbone_agents"
    if (cand / "compilers").is_dir():
        return cand
    return None


def _stems(folder: Path, exclude: set[str]) -> list[str]:
    if not folder.is_dir():
        return []
    return sorted(p.stem for p in folder.glob("*.py") if p.stem not in exclude)


def detect_capabilities() -> Capabilities:
    root, source = _detect_root()
    if root is None:
        return Capabilities(found=False, root=None, source="none")
    pkg = _package_dir(root)
    if pkg is None:
        return Capabilities(found=False, root=str(root), source=source)

    compilers = _stems(pkg / "compilers", _EXCLUDED | {"test_generator"})
    adapters = _stems(pkg / "framework_adapters", _EXCLUDED)
    specialists = _stems(pkg / "agents" / "specialists", _EXCLUDED)
    kernels_dir = pkg / "kernels"
    kernels = (
        sorted(p.name[: -len("_kernel.py")] for p in kernels_dir.glob("*_kernel.py"))
        if kernels_dir.is_dir()
        else []
    )
    modules = {k: (pkg / k).is_dir() for k in _MODULE_KEYS}
    wrapped = [
        "delegation",
        "swarms",
        "messaging",
        "workflow",
        "llm_integration",
        "learning",
        "compilers",
        "hardware_compilers",
        "multimodal_compilers",
        "workflow_compiler",
        "multi_agent",
        "reverse_engine",
    ]
    wrapped_backbone: list[str] = []
    for azmy_name in wrapped:
        wrapped_backbone.extend(_WRAPPER_TO_BACKBONE.get(azmy_name, []))
    wrapped_backbone = sorted(set(wrapped_backbone))

    return Capabilities(
        found=True,
        root=str(root),
        source=source,
        compilers=compilers,
        framework_adapters=adapters,
        specialists=specialists,
        kernels=kernels,
        modules=modules,
        wrapped_modules=wrapped,
        wrapped_backbone_modules=wrapped_backbone,
        unwrapped_backbone_modules=[],
    )
