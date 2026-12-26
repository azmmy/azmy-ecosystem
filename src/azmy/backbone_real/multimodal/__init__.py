"""وحدة الوسائط المتعددة (Multimodal Module)"""
from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "IngestionGateway": (".ingestion_gateway", "IngestionGateway"),
    "MediaAnalysis": (".ingestion_gateway", "MediaAnalysis"),
    "MediaType": (".ingestion_gateway", "MediaType"),
    "SandboxRunner": (".sandbox_runner", "SandboxRunner"),
    "SandboxResult": (".sandbox_runner", "SandboxResult"),
    "LazyMediaLoader": (".native_analyzers", "LazyMediaLoader"),
    "get_native_metadata": (".native_analyzers", "get_native_metadata"),
    "analyze_pdf_safely": (".complex_parsers", "analyze_pdf_safely"),
    "analyze_office_safely": (".complex_parsers", "analyze_office_safely"),
}

__all__ = list(_LAZY_EXPORTS.keys())


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = _import_module(target[0], package=__name__)
    value = getattr(mod, target[1])
    globals()[name] = value
    return value
