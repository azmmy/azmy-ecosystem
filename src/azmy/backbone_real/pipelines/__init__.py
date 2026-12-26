"""طبقة الأنابيب — عزل العمليات الثقيلة عن العقل."""
from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "BasePipeline": (".base", "BasePipeline"),
    "PipelineResult": (".base", "PipelineResult"),
    "TestPipeline": (".test_pipeline", "TestPipeline"),
    "TestReport": (".test_pipeline", "TestReport"),
    "LintPipeline": (".lint_pipeline", "LintPipeline"),
    "LintReport": (".lint_pipeline", "LintReport"),
    "SecurityPipeline": (".security_pipeline", "SecurityPipeline"),
    "SecurityReport": (".security_pipeline", "SecurityReport"),
    "CoveragePipeline": (".coverage_pipeline", "CoveragePipeline"),
    "CoverageReport": (".coverage_pipeline", "CoverageReport"),
    "TypeCheckPipeline": (".typecheck_pipeline", "TypeCheckPipeline"),
    "TypeCheckReport": (".typecheck_pipeline", "TypeCheckReport"),
    "FormatPipeline": (".format_pipeline", "FormatPipeline"),
    "FormatReport": (".format_pipeline", "FormatReport"),
}


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = _import_module(target[0], package=__name__)
    value = getattr(mod, target[1])
    globals()[name] = value
    return value

__all__ = [
    "BasePipeline",
    "PipelineResult",
    "TestPipeline",
    "TestReport",
    "LintPipeline",
    "LintReport",
    "SecurityPipeline",
    "SecurityReport",
    "CoveragePipeline",
    "CoverageReport",
    "TypeCheckPipeline",
    "TypeCheckReport",
    "FormatPipeline",
    "FormatReport",
]
