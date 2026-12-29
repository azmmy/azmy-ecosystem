"""Lazy public pipelines API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "BasePipeline": "azmy.backbone_real.pipelines.base",
    "PipelineResult": "azmy.backbone_real.pipelines.base",
    "CoveragePipeline": "azmy.backbone_real.pipelines.coverage_pipeline",
    "FormatPipeline": "azmy.backbone_real.pipelines.format_pipeline",
    "LintPipeline": "azmy.backbone_real.pipelines.lint_pipeline",
    "SecurityPipeline": "azmy.backbone_real.pipelines.security_pipeline",
    "TestPipeline": "azmy.backbone_real.pipelines.test_pipeline",
    "TypeCheckPipeline": "azmy.backbone_real.pipelines.typecheck_pipeline",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
