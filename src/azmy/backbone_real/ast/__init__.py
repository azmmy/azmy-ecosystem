"""AST package — public API.

Provides:
    decompile(source_code, framework) -> dict
"""
from __future__ import annotations

from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "decompile": (".decompiler", "decompile"),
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


def get_go_parser():
    """Returns the Go parser module."""
    from .parsers import golang
    return golang


def get_rust_parser():
    """Returns the Rust parser module."""
    from .parsers import rust
    return rust


def get_java_kotlin_parser():
    """Returns the Java/Kotlin parser module."""
    from .parsers import java_kotlin
    return java_kotlin


def get_c_cpp_parser():
    """Returns the C/C++ parser module."""
    from .parsers import c_cpp
    return c_cpp
