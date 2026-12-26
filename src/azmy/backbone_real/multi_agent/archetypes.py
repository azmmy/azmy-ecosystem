"""Researcher archetype: task specs + tool-backed agents. Tools are injected."""
from typing import Any, Callable, Dict, List, Optional

from .chunking import chunk_text


class ToolError(RuntimeError):
    pass


def _unwrap(result: Any, key: str) -> str:
    if not isinstance(result, dict):
        raise ToolError("tool returned a non-dict result")
    if result.get("status") != "success":
        raise ToolError(str(result.get(key) or result.get("status")))
    value = result.get(key)
    if not isinstance(value, str):
        raise ToolError(f"tool result missing '{key}'")
    return value


def researcher_agents(transcribe: Callable[..., Any], summarize: Callable[..., Any],
                      translate: Callable[..., Any], ratio: float = 0.3,
                      target_lang: str = "en",
                      chunk_chars: Optional[int] = None) -> Dict[str, Callable[[dict], Any]]:
    if chunk_chars is not None and chunk_chars < 100:
        raise ValueError("chunk_chars must be >= 100")
    def a_transcribe(p: dict) -> str:
        text = _unwrap(transcribe(url=p["description"]), "transcript")
        return text if chunk_chars is None else chunk_text(text, chunk_chars)

    def a_summarize(p: dict) -> str:
        src = p["inputs"]["transcribe"]
        if isinstance(src, list):
            return [_unwrap(summarize(text=c, ratio=ratio), "summary") for c in src]
        return _unwrap(summarize(text=src, ratio=ratio), "summary")

    def a_translate(p: dict) -> str:
        src = p["inputs"]["summarize"]
        if isinstance(src, list):
            return [_unwrap(translate(text=c, target_lang=target_lang), "translated_text")
                    for c in src]
        return _unwrap(translate(text=src, target_lang=target_lang), "translated_text")

    return {"researcher.transcribe": a_transcribe,
            "researcher.summarize": a_summarize,
            "researcher.translate": a_translate}


def researcher_specs(url: str) -> List[dict]:
    return [
        {"id": "transcribe", "description": url, "agent": "researcher.transcribe"},
        {"id": "summarize", "depends_on": ["transcribe"], "agent": "researcher.summarize"},
        {"id": "translate", "depends_on": ["summarize"], "agent": "researcher.translate"},
    ]
