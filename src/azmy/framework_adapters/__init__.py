"""Lazy public framework_adapters API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "CrewAICompiler": "azmy.backbone_real.framework_adapters.crewai_compiler",
    "LangChainCompiler": "azmy.backbone_real.framework_adapters.langchain_compiler",
    "LlamaIndexCompiler": "azmy.backbone_real.framework_adapters.llamaindex_compiler",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
