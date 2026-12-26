"""
Generators Factory Module.
Provides lazy-loaded access to specific code generators to maintain core isolation.
"""
from __future__ import annotations

from importlib import import_module as _import_module
from typing import Any, Dict

_LAZY_EXPORTS: dict[str, tuple[str, str | None]] = {
    "test_generator": (".test_generator", None),
    "doc_generator": (".doc_generator", None),
    "integration_test_generator": (".integration_test_generator", None),
}

__all__ = [
    "get_test_generator",
    "get_doc_generator",
    "get_integration_test_generator",
    *_LAZY_EXPORTS.keys(),
]


def get_test_generator():
    from . import test_generator
    return test_generator


def get_doc_generator():
    from . import doc_generator
    return doc_generator


def get_integration_test_generator():
    """Returns the integration test generator module, lazily importing it."""
    from . import integration_test_generator
    return integration_test_generator


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod_name, attr_name = target
    mod = _import_module(mod_name, package=__name__)
    value = mod if attr_name is None else getattr(mod, attr_name)
    globals()[name] = value
    return value
