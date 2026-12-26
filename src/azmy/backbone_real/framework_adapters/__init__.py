"""
Framework Adapters Module - مترجمات أطر الوكلاء المتعددة
"""
from __future__ import annotations

from importlib import import_module as _import_module

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    "CrewAICompiler": (".crewai_compiler", "CrewAICompiler"),
    "LlamaIndexCompiler": (".llamaindex_compiler", "LlamaIndexCompiler"),
    "LangChainCompiler": (".langchain_compiler", "LangChainCompiler"),
}

__all__ = list(_LAZY_EXPORTS.keys())
__version__ = "1.0.0"


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = _import_module(target[0], package=__name__)
    value = getattr(mod, target[1])
    globals()[name] = value
    return value
