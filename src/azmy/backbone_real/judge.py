"""LLM-as-judge — تقييم كمّي للردود (v4.8).

يستخدم Gemini (google-genai SDK) لتقييم الردود وفق معايير.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any


from .metrics import track
from .telemetry import trace


def _load_genai():
    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise ImportError("Please install google-genai: pip install google-genai") from exc
    return genai, types


DEFAULT_MODEL = "gemini-3.5-flash-lite"

DEFAULT_CRITERIA = {
    "relevance": "هل الرد يجيب على السؤال؟",
    "completeness": "هل الرد شامل؟",
    "clarity": "هل الرد واضح؟",
}


def _build_prompt(response: str, criteria: dict[str, str]) -> str:
    """بناء prompt للمُقيّم."""
    lines = [
        "أنت قاضٍ محايد. قيّم الرد التالي.",
        "",
        "**الرد:**",
        response,
        "",
        "**المعايير:**",
    ]
    for name, desc in criteria.items():
        lines.append(f"- {name}: {desc}")
    lines.append("")
    lines.append("**المخرجات (JSON فقط، بدون شرح):**")
    lines.append('{"scores": {"<name>": <0-10>, ...}, "overall": <0-10>, "reasoning": "<short>"}')
    return "\n".join(lines)


def _parse_json(text: str) -> dict[str, Any]:
    """استخراج JSON من نص (قد يحتوي ```json ... ```)."""
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        text = match.group(1)
    else:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            text = match.group(0)

    return json.loads(text)


def judge(
    response: str,
    criteria: dict[str, str] | None = None,
    model: str = DEFAULT_MODEL,
) -> dict[str, Any]:
    """يُقيّم رداً باستخدام Gemini.

    Args:
        response: الرد المراد تقييمه.
        criteria: dict (name → description). default: DEFAULT_CRITERIA.
        model: Gemini model name.

    Returns:
        dict: {"scores": {...}, "overall": float, "reasoning": str}

    Raises:
        ValueError: if GOOGLE_API_KEY not set.
        RuntimeError: if Gemini call fails.
    """
    if criteria is None:
        criteria = DEFAULT_CRITERIA

    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY غير معيّن")

    prompt = _build_prompt(response, criteria)

    client = (_load_genai()[0]).Client(api_key=api_key)
    try:
        with trace("judge", {"model": model}):
            with track("judge", model=model) as metrics:
                result = client.models.generate_content(
                model=model,
                contents=prompt,
                config=(_load_genai()[1]).GenerateContentConfig(
                    temperature=0.1,
                    response_mime_type="application/json",
                ),
            )
            text = result.text

            # usage_metadata (v4.9)
            usage = getattr(result, "usage_metadata", None)
            if usage:
                metrics.tokens_in = getattr(usage, "prompt_token_count", 0) or 0
                metrics.tokens_out = getattr(usage, "candidates_token_count", 0) or 0
    except Exception as e:
        raise RuntimeError(f"Gemini call failed: {type(e).__name__}: {e}")

    try:
        parsed = _parse_json(text)
    except Exception as e:
        raise RuntimeError(f"JSON parse failed: {e}\nText: {text[:200]}")

    if "scores" not in parsed or "overall" not in parsed:
        raise RuntimeError(f"Invalid response: {parsed}")

    if not parsed["overall"]:
        scores = parsed["scores"]
        parsed["overall"] = sum(scores.values()) / len(scores) if scores else 0.0

    return parsed
