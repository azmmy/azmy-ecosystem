"""Lazy public code_generation API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "CodeGenerator": "azmy.backbone_real.code_generation.code_generator",
    "ValidationResult": "azmy.backbone_real.code_generation.generated_code_validator",
    "GeneratedCodeValidator": "azmy.backbone_real.code_generation.generated_code_validator",
    "TemplateEngine": "azmy.backbone_real.code_generation.template_engine",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
