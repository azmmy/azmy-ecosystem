"""Lazy public agent_tools API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "ContractField": "azmy.backbone_real.agent_tools.agent_contract",
    "AgentContract": "azmy.backbone_real.agent_tools.agent_contract",
    "SummarizationTool": "azmy.backbone_real.agent_tools.summarization_tool",
    "register_summarization_tool": (
        "azmy.backbone_real.agent_tools.summarization_tool"
    ),
    "ToolRegistry": "azmy.backbone_real.agent_tools.tool_registry",
    "TranslationTool": "azmy.backbone_real.agent_tools.translation_tool",
    "register_translation_tool": (
        "azmy.backbone_real.agent_tools.translation_tool"
    ),
    "YouTubeTranscriptTool": (
        "azmy.backbone_real.agent_tools.youtube_transcript"
    ),
    "register_youtube_transcript": (
        "azmy.backbone_real.agent_tools.youtube_transcript"
    ),
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
