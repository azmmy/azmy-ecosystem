"""Heuristic evolution rules — v8.11.0a1.

Local rules that produce Suggestion objects from contract + metrics, without Gemini.
These are the offline-first baseline; Gemini analyzer is compared against them.
"""
from __future__ import annotations
import hashlib
import uuid
from typing import Any

from .schema import EvolutionPlan, Suggestion, SuggestionType


def _contract_hash(contract: dict) -> str:
    """Stable SHA-256 of contract (for traceability)."""
    import json
    blob = json.dumps(contract, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:16]


def _new_id() -> str:
    return str(uuid.uuid4())


def _suggest(
    stype: SuggestionType,
    target: str,
    from_value: Any,
    to_value: Any,
    reason: str,
    confidence: float,
) -> Suggestion:
    return Suggestion(
        suggestion_id=_new_id(),
        type=stype,
        target=target,
        from_value=from_value,
        to_value=to_value,
        reason=reason,
        source="heuristic",
        confidence=confidence,
    )


def _pattern_of(contract: dict) -> str:
    """Read selected_pattern from project_metadata (with template fallback)."""
    md = contract.get("project_metadata", {}) or {}
    return md.get("selected_pattern") or contract.get("template", "")


def _agent_name(agent: dict, idx: int) -> str:
    """Read role_id (with name fallback)."""
    return agent.get("role_id") or agent.get("name") or f"agent_{idx}"


def _get_max_turns(agent: dict) -> int:
    """Read max_turns; default 3."""
    return int(agent.get("max_turns", 3))


def _get_timeout(agent: dict) -> float | None:
    """Read config.timeout_seconds if present."""
    cfg = agent.get("config") or {}
    v = cfg.get("timeout_seconds")
    return float(v) if v is not None else None


def analyze(contract: dict, metrics: dict) -> EvolutionPlan:
    """Apply heuristic rules to real contracts.json structure."""
    suggestions: list[Suggestion] = []
    agents = contract.get("agents", [])

    # Rule 1: RETRY (max_turns) if failure_rate > 0.3
    failure_rate = float(metrics.get("failure_rate", 0.0))
    if failure_rate > 0.3:
        for i, agent in enumerate(agents):
            current = _get_max_turns(agent)
            if current < 5:
                suggestions.append(_suggest(
                    SuggestionType.RETRY,
                    f"agents[{i}].max_turns",
                    current,
                    min(current + 2, 5),
                    f"metric: failure_rate={failure_rate:.2f} > 0.3 (max_turns {current}→{min(current+2,5)})",
                    confidence=0.85,
                ))

    # Rule 2: TIMEOUT if avg_latency is high and timeout is missing/too low
    avg_latency = float(metrics.get("avg_latency_seconds", 0.0))
    if avg_latency > 0:
        for i, agent in enumerate(agents):
            current_timeout = _get_timeout(agent)
            if current_timeout is None:
                # Suggest adding a timeout if latency is concerning
                if avg_latency > 20:
                    suggestions.append(_suggest(
                        SuggestionType.TIMEOUT,
                        f"agents[{i}].config.timeout_seconds",
                        None,
                        60.0,
                        f"metric: avg_latency={avg_latency:.1f}s and no timeout set",
                        confidence=0.6,
                    ))
            elif avg_latency > 0.8 * current_timeout:
                suggestions.append(_suggest(
                    SuggestionType.TIMEOUT,
                    f"agents[{i}].config.timeout_seconds",
                    current_timeout,
                    current_timeout * 2,
                    f"metric: avg_latency={avg_latency:.1f}s > 0.8 * timeout={current_timeout:.1f}s",
                    confidence=0.75,
                ))

    # Rule 3: COST if agent unused
    calls = metrics.get("agent_calls", {})
    if calls:
        for i, agent in enumerate(agents):
            name = _agent_name(agent, i)
            if calls.get(name, 0) == 0:
                suggestions.append(_suggest(
                    SuggestionType.COST,
                    f"agents[{i}]",
                    name,
                    "remove_or_merge",
                    f"metric: agent '{name}' has 0 calls in last {metrics.get('runs', 100)} runs",
                    confidence=0.5,
                ))

    # Rule 4: TEMPLATE if router + low accuracy
    pattern = _pattern_of(contract)
    accuracy = float(metrics.get("accuracy", 1.0))
    if pattern == "router" and accuracy < 0.7:
        suggestions.append(_suggest(
            SuggestionType.TEMPLATE,
            "project_metadata.selected_pattern",
            "router",
            "debate",
            f"metric: accuracy={accuracy:.2f} < 0.7 on router pattern",
            confidence=0.6,
        ))

    return EvolutionPlan(
        project=metrics.get("project", "unknown"),
        contract_hash=_contract_hash(contract),
        suggestions=suggestions,
        generated_by="heuristic",
        gemini_used=False,
    )
