"""
PTX Analysis Engine Submodule
Strictly lazy-loaded, no heavy dependencies.
"""
from __future__ import annotations

from importlib import import_module as _import_module

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    "analyze_stalls": (".analyzer", "analyze_stalls"),
    "analyze_ptx_code": (".analyzer", "analyze_ptx_code"),
    "PTXInstruction": (".instructions", "PTXInstruction"),
    "PTXKernel": (".instructions", "PTXKernel"),
    "parse_instruction": (".instructions", "parse_instruction"),
    "parse_ptx_code": (".instructions", "parse_ptx_code"),
}

__all__ = list(_LAZY_EXPORTS.keys())


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = _import_module(target[0], package=__name__)
    value = getattr(mod, target[1])
    globals()[name] = value
    return value
