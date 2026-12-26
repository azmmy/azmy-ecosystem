"""
Agent Tools Module - طبقة العقود والأدوات الوكيلية
"""
from importlib import import_module as _import_module

__version__ = "1.0.0"

_LAZY_EXPORTS = {
    "AgentContract": (".agent_contract", "AgentContract"),
    "ContractField": (".agent_contract", "ContractField"),
    "ToolRegistry": (".tool_registry", "ToolRegistry"),
    "YouTubeTranscriptTool": (".youtube_transcript", "YouTubeTranscriptTool"),
    "SummarizationTool": (".summarization_tool", "SummarizationTool"),
    "TranslationTool": (".translation_tool", "TranslationTool"),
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
