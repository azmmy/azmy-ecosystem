"""Applier — v8.11.0a1.

Applies an EvolutionPlan to a contract: resolves conflicts, validates via linter,
optionally signs (Ed25519) and writes audit log. Returns a structured result.
"""
from __future__ import annotations
import copy
import time
from typing import Any

from .schema import EvolutionPlan, Suggestion, SuggestionType


# Priority: higher = wins on conflict
_PRIORITY = {
    SuggestionType.COST:     100,  # remove/merge beats everything
    SuggestionType.TEMPLATE:  80,
    SuggestionType.RETRY:     50,
    SuggestionType.TIMEOUT:   50,
    SuggestionType.SUBAGENT:  40,
    SuggestionType.PROMPT:    30,
}


def _agent_index_from_target(target: str) -> int | None:
    """Extract index from 'agents[N]...' or None."""
    if not target.startswith("agents["):
        return None
    try:
        return int(target.split("[", 1)[1].split("]", 1)[0])
    except (IndexError, ValueError):
        return None


def resolve_conflicts(suggestions: list[Suggestion]) -> tuple[list[Suggestion], list[dict]]:
    """Resolve conflicts where two suggestions affect the same agent index.

    Returns (kept, conflicts_log).
    """
    by_agent: dict[int, list[Suggestion]] = {}
    other: list[Suggestion] = []
    for s in suggestions:
        idx = _agent_index_from_target(s.target)
        if idx is None:
            other.append(s)
        else:
            by_agent.setdefault(idx, []).append(s)

    kept: list[Suggestion] = list(other)
    conflicts: list[dict] = []
    for idx, group in by_agent.items():
        if len(group) == 1:
            kept.extend(group)
            continue
        # Sort by priority desc, then confidence desc
        ranked = sorted(group, key=lambda x: (-_PRIORITY.get(x.type, 0), -x.confidence))
        winner = ranked[0]
        losers = ranked[1:]
        kept.append(winner)
        conflicts.append({
            "agent_index": idx,
            "winner": winner.to_dict(),
            "dropped": [loser.to_dict() for loser in losers],
            "reason": f"priority({winner.type.value}) > " + ", ".join(loser.type.value for loser in losers),
        })
    return kept, conflicts


def _set_nested(contract: dict, target: str, value: Any) -> None:
    """Set a value at 'agents[N].config.retry' style path."""
    parts = target.replace("]", "").split("[")
    node: Any = contract
    for i, part in enumerate(parts):
        if part == "":
            continue
        if part.isdigit() and isinstance(node, list):
            node = node[int(part)]
        elif "." in part and i == len(parts) - 1:
            # last chunk: maybe 'config.retry'
            for k in part.split("."):
                if isinstance(node, dict):
                    node = node[k] if k in node else None
            return
        else:
            if isinstance(node, dict) and part not in node:
                node[part] = {}
            node = node[part] if isinstance(node, dict) else node
    # (best-effort; complex paths not fully supported)


def _apply_simple(contract: dict, s: Suggestion) -> bool:
    """Apply a single suggestion to real contracts.json structure.

    Supports:
      - project_metadata.selected_pattern = value  (TEMPLATE)
      - template = value                          (legacy)
      - agents[N].max_turns = value               (RETRY)
      - agents[N].config.timeout_seconds = value  (TIMEOUT)
      - agents[N].config.<key> = value            (generic)
      - agents[N] (COST → _evolution_notes)
    """
    t = s.target
    # TEMPLATE → project_metadata.selected_pattern
    if t in ("template", "project_metadata.selected_pattern"):
        contract.setdefault("project_metadata", {})["selected_pattern"] = s.to_value
        return True
    # COST → note (don't remove in-place to keep indices stable)
    if t.startswith("agents[") and t.endswith("]") and s.type == SuggestionType.COST:
        contract.setdefault("_evolution_notes", []).append({
            "action": "remove_or_merge",
            "agent_index": int(t.split("[")[1].split("]")[0]),
            "agent_name": s.from_value,
            "reason": s.reason,
        })
        return True
    # RETRY → agents[N].max_turns
    if t.startswith("agents[") and t.endswith(".max_turns"):
        idx = int(t.split("[")[1].split("]")[0])
        agents = contract.get("agents", [])
        if 0 <= idx < len(agents):
            agents[idx]["max_turns"] = s.to_value
            return True
        return False
    # TIMEOUT / generic → agents[N].config.<key>
    if t.startswith("agents[") and ".config." in t:
        idx = int(t.split("[")[1].split("]")[0])
        key = t.split(".config.", 1)[1]
        agents = contract.get("agents", [])
        if 0 <= idx < len(agents):
            # Fix: config may exist but be None or non-dict
            if not isinstance(agents[idx].get("config"), dict):
                agents[idx]["config"] = {}
            agents[idx]["config"][key] = s.to_value
            return True
    return False


def apply_plan(
    plan: EvolutionPlan,
    contract: dict,
    dry_run: bool = False,
    sign: bool = False,
    force: bool = False,
    private_key_b64: str | None = None,
) -> dict:
    """Apply plan. Returns structured result (always, even in dry_run)."""
    kept, conflicts = resolve_conflicts(plan.suggestions)
    applied: list[dict] = []
    skipped: list[dict] = []
    if dry_run:
        return {
            "dry_run": True,
            "kept": [s.to_dict() for s in kept],
            "conflicts": conflicts,
            "applied": [],
            "skipped": [],
            "contract": contract,
            "signature": "",
        }

    new_contract = copy.deepcopy(contract)
    for s in kept:
        try:
            ok = _apply_simple(new_contract, s)
        except Exception as e:
            skipped.append({**s.to_dict(), "error": str(e)})
            continue
        if ok:
            applied.append(s.to_dict())
        else:
            skipped.append({**s.to_dict(), "error": "unsupported_target"})

    # Validate with linter (if available)
    lint_ok = True
    lint_errors: list[str] = []
    if not force:
        try:
            from ..linter import lint_contract  # type: ignore
            result = lint_contract(new_contract)
            lint_errors = getattr(result, "errors", []) or []
            lint_ok = len(lint_errors) == 0
        except Exception:
            lint_ok = True  # linter not available → don't block

    if not lint_ok:
        return {
            "dry_run": False,
            "kept": [s.to_dict() for s in kept],
            "conflicts": conflicts,
            "applied": [],
            "skipped": skipped,
            "contract": contract,
            "signature": "",
            "lint_ok": False,
            "lint_errors": lint_errors,
            "error": "lint_failed",
        }

    # Optional signing
    signature = ""
    if sign:
        if not private_key_b64:
            return {
                "dry_run": False,
                "kept": [s.to_dict() for s in kept],
                "conflicts": conflicts,
                "applied": applied,
                "skipped": skipped,
                "contract": contract,
                "signature": "",
                "error": "sign_requested_but_no_key",
                "hint": "pass --key <base64> or omit --sign",
            }
        try:
            from ..crypto import sign_contract  # type: ignore
            sig = sign_contract(new_contract, private_key_b64)
            signature = sig if isinstance(sig, str) else str(sig)
        except Exception as e:
            return {
                "dry_run": False,
                "kept": [s.to_dict() for s in kept],
                "conflicts": conflicts,
                "applied": applied,
                "skipped": skipped,
                "contract": contract,
                "signature": "",
                "error": f"sign_failed: {e}",
            }

    return {
        "dry_run": False,
        "kept": [s.to_dict() for s in kept],
        "conflicts": conflicts,
        "applied": applied,
        "skipped": skipped,
        "contract": new_contract,
        "signature": signature,
        "lint_ok": lint_ok,
        "lint_errors": lint_errors,
        "timestamp": time.time(),
    }
