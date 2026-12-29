"""Lazy public ast API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "get_go_parser": "azmy.backbone_real.ast",
    "get_rust_parser": "azmy.backbone_real.ast",
    "get_java_kotlin_parser": "azmy.backbone_real.ast",
    "get_c_cpp_parser": "azmy.backbone_real.ast",
    "decompile": "azmy.backbone_real.ast.decompiler",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
