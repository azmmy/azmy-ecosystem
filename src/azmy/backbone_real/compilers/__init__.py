"""Compiler plugins — each framework implements CompilerPlugin / BaseCompiler."""
from __future__ import annotations

from importlib import import_module as _import_module

__all__ = [
    "BaseCompiler",
    "CompilerPlugin",
    "CompilerCapabilities",
    "CompileOutput",
    "REGISTRY",
    "get",
    "register",
    "write_generated",
    "to_ir",
    "is_ir",
    "escape_py_string",
    "compiler_supports_pattern",
    "DEFAULT_LLM_MODEL",
    "DEFAULT_DEBATE_MAX_ROUNDS",
]

_auto_registered = False


def _auto_register() -> None:
    """Best-effort registration of built-in plugins."""
    global _auto_registered
    if _auto_registered:
        return
    _auto_registered = True

    base_mod = _import_module(".base", package=__name__)
    register_fn = getattr(base_mod, "register")

    _plugins = [
        (".langgraph", "LangGraphCompiler"),
        (".pydantic_ai", "PydanticAICompiler"),
        (".crewai", "CrewAICompiler"),
        (".autogen", "AutoGenCompiler"),
        (".edge", "EdgeCompiler"),
        (".llamaindex", "LlamaIndexCompiler"),
        (".smolagents", "SmolagentsCompiler"),
        (".dspy", "DSPyCompiler"),
        (".haystack", "HaystackCompiler"),
        (".semantic_kernel", "SemanticKernelCompiler"),
    ]
    for mod_rel, cls_name in _plugins:
        try:
            mod = _import_module(mod_rel, package=__name__)
            plugin_cls = getattr(mod, cls_name)
            register_fn(plugin_cls())
        except ImportError:
            pass


def __getattr__(name: str):
    if name in __all__:
        base_mod = _import_module(".base", package=__name__)
        if name == "REGISTRY":
            _auto_register()
        if hasattr(base_mod, name):
            val = getattr(base_mod, name)
            globals()[name] = val
            return val
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def get_haystack_compiler():
    return _import_module(".haystack", package=__name__)


def get_dspy_compiler():
    return _import_module(".dspy", package=__name__)


def get_semantic_kernel_compiler():
    return _import_module(".semantic_kernel", package=__name__)
