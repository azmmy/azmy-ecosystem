"""Lazy public LLM API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "LLMAdapter": "azmy.backbone_real.llm.adapter",
    "get_api_key": "azmy.backbone_real.llm.config",
    "get_model": "azmy.backbone_real.llm.config",
    "get_provider": "azmy.backbone_real.llm.config",
    "get_base_url": "azmy.backbone_real.llm.config",
    "OfflineProvider": "azmy.backbone_real.llm.providers",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
