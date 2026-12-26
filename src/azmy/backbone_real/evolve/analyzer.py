"""Gemini analyzer — v8.11.0a1.

Optional Gemini-backed layer that suggests improvements from contract + metrics + audit.
Falls back to heuristics on any failure (network, key, JSON parse).
"""
from __future__ import annotations
import json
import os
from typing import Any

from .schema import EvolutionPlan, Suggestion, SuggestionType
from . import heuristics


_PROMPT = """You are a contract evolution analyzer for Backbone Agent Compiler.
Given a JSON contract and its runtime metrics, suggest improvements as STRICT JSON.

Output schema:
{"suggestions": [{"type": "retry|timeout|template|subagent|prompt|cost", "target": "path.in.contract", "from_value": <any>, "to_value": <any>, "reason": "short", "confidence": 0.0-1.0}]}

Rules:
- Only suggest changes that are measurable from the given metrics.
- Confidence must reflect how certain you are.
- No markdown, no explanations, only JSON.
- Max 5 suggestions.

Contract:
{contract}

Metrics:
{metrics}

Audit (last 5 entries):
{audit}
"""


def _build_prompt(contract: dict, metrics: dict, audit_log: list[dict] | None) -> str:
    audit = audit_log[-5:] if audit_log else []
    # v8.11.0 fix: use .replace() not .format() because _PROMPT contains
    # literal JSON braces ({"suggestions": ...}) which .format() would misparse.
    prompt = _PROMPT
    prompt = prompt.replace("{contract}", json.dumps(contract, ensure_ascii=False, indent=2))
    prompt = prompt.replace("{metrics}", json.dumps(metrics, ensure_ascii=False, indent=2))
    prompt = prompt.replace("{audit}", json.dumps(audit, ensure_ascii=False, indent=2))
    return prompt


def _parse_response(text: str) -> list[Suggestion]:
    """Parse Gemini JSON response into Suggestion objects. Returns [] on any error."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return []
    raw = data.get("suggestions", [])
    out: list[Suggestion] = []
    for i, item in enumerate(raw):
        try:
            stype = SuggestionType(item["type"])
            out.append(Suggestion(
                suggestion_id=f"gem-{i}-{os.urandom(4).hex()}",
                type=stype,
                target=str(item.get("target", "")),
                from_value=item.get("from_value"),
                to_value=item.get("to_value"),
                reason=str(item.get("reason", "gemini")),
                source="gemini",
                confidence=float(item.get("confidence", 0.5)),
            ))
        except (KeyError, ValueError):
            continue
    return out


def analyze_with_gemini(
    contract: dict,
    metrics: dict,
    audit_log: list[dict] | None = None,
    api_key: str | None = None,
) -> EvolutionPlan:
    """Try Gemini; on any failure fall back to heuristics (fail-safe)."""
    key = api_key or os.environ.get("GOOGLE_API_KEY", "")
    if not key:
        plan = heuristics.analyze(contract, metrics)
        plan.gemini_used = False
        return plan

    try:
        from google import genai  # type: ignore
    except ImportError:
        plan = heuristics.analyze(contract, metrics)
        plan.gemini_used = False
        return plan

    try:
        client = genai.Client(api_key=key)
        prompt = _build_prompt(contract, metrics, audit_log)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        text = getattr(response, "text", "") or ""
        suggestions = _parse_response(text)
        if not suggestions:
            raise ValueError("empty gemini suggestions")
        return EvolutionPlan(
            project=metrics.get("project", "unknown"),
            contract_hash=heuristics._contract_hash(contract),
            suggestions=suggestions,
            generated_by="gemini",
            gemini_used=True,
        )
    except Exception:
        plan = heuristics.analyze(contract, metrics)
        plan.gemini_used = False
        return plan
