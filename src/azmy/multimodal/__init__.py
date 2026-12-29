"""Lazy public multimodal API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "analyze_office_safely": "azmy.backbone_real.multimodal.complex_parsers.office_analyzer",
    "analyze_pdf_safely": "azmy.backbone_real.multimodal.complex_parsers.pdf_analyzer",
    "MediaType": "azmy.backbone_real.multimodal.ingestion_gateway",
    "MediaAnalysis": "azmy.backbone_real.multimodal.ingestion_gateway",
    "IngestionGateway": "azmy.backbone_real.multimodal.ingestion_gateway",
    "LazyMediaLoader": "azmy.backbone_real.multimodal.native_analyzers",
    "SandboxResult": "azmy.backbone_real.multimodal.sandbox_runner",
    "SandboxRunner": "azmy.backbone_real.multimodal.sandbox_runner",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
