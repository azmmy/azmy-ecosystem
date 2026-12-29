"""Lazy public evolve API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "analyze_with_gemini": "azmy.backbone_real.evolve.analyzer",
    "resolve_conflicts": "azmy.backbone_real.evolve.applier",
    "apply_plan": "azmy.backbone_real.evolve.applier",
    "analyze": "azmy.backbone_real.evolve.heuristics",
    "SuggestionType": "azmy.backbone_real.evolve.schema",
    "Suggestion": "azmy.backbone_real.evolve.schema",
    "EvolutionPlan": "azmy.backbone_real.evolve.schema",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
