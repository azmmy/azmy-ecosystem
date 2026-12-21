from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from azmy.adapters.content_creator import (
    NormalizedScriptContract,
    ScriptResult,
    VideoScriptStudioAgent,
    normalize_script_result_for_delegation,
)


def _parse_duration_seconds(raw_duration: Any) -> int | None:
    if isinstance(raw_duration, (int, float)) and not isinstance(raw_duration, bool):
        return int(raw_duration)
    if not isinstance(raw_duration, str):
        return None
    text = raw_duration.strip().lower()
    if match := re.fullmatch(r"(\d+)\s*s", text):
        return int(match.group(1))
    if match := re.fullmatch(r"(\d+)\s*m", text):
        return int(match.group(1)) * 60
    return None


@dataclass(frozen=True)
class OrchestratorDecision:
    allowed: bool
    agent_id: str
    reasons: tuple[str, ...] = ()
    audit_payload: dict[str, Any] = field(default_factory=dict)


class FakeOrchestrator:
    def __init__(
        self,
        *,
        allowed_scopes: set[str] | None = None,
        max_duration_seconds: int = 120,
        max_output_chars: int = 4000,
    ) -> None:
        self.allowed_scopes = (
            set(allowed_scopes)
            if allowed_scopes is not None
            else {"content:generate", "delegation:dispatch"}
        )
        self.max_duration_seconds = max_duration_seconds
        self.max_output_chars = max_output_chars
        self.dispatched: list[dict[str, Any]] = []

    def evaluate_contract(
        self,
        contract: NormalizedScriptContract,
        *,
        required_scope: str = "content:generate",
    ) -> OrchestratorDecision:
        reasons: list[str] = []
        agent_id = str(contract.metadata.get("agent_id", "unknown"))

        if agent_id != "video_script_studio":
            reasons.append(f"unauthorized_agent:{agent_id}")
        if required_scope not in self.allowed_scopes:
            reasons.append(f"missing_scope:{required_scope}")
        if not contract.success or contract.status != "completed":
            reasons.append(f"invalid_contract_status:{contract.status}")
        if len(contract.output) > self.max_output_chars:
            reasons.append(
                f"output_exceeds_limit:{len(contract.output)}>{self.max_output_chars}"
            )

        duration_sec = _parse_duration_seconds(contract.metadata.get("duration"))
        if duration_sec is not None and duration_sec > self.max_duration_seconds:
            reasons.append(
                f"duration_exceeds_limit:{duration_sec}s>{self.max_duration_seconds}s"
            )

        payload = contract.to_dict()
        allowed = len(reasons) == 0
        if allowed:
            self.dispatched.append(payload)

        return OrchestratorDecision(
            allowed=allowed,
            agent_id=agent_id,
            reasons=tuple(reasons),
            audit_payload={
                "source_adapter": payload["source_adapter"],
                "contract_version": payload["metadata"].get("contract_version"),
                "duration_seconds": duration_sec,
                "output_chars": len(contract.output),
            },
        )


def test_fake_orchestrator_accepts_valid_normalized_contract() -> None:
    agent = VideoScriptStudioAgent()
    script = agent.process(topic="الوكلاء المحليون", tone="واضح", duration="60s")
    script.metadata["duration"] = "60s"

    contract = normalize_script_result_for_delegation(script)
    orchestrator = FakeOrchestrator(
        allowed_scopes={"content:generate"},
        max_duration_seconds=90,
        max_output_chars=2000,
    )
    decision = orchestrator.evaluate_contract(contract)

    assert decision.allowed is True
    assert decision.agent_id == "video_script_studio"
    assert decision.reasons == ()
    assert decision.audit_payload["duration_seconds"] == 60
    assert len(orchestrator.dispatched) == 1


def test_fake_orchestrator_denies_missing_scope_without_mutating_contract() -> None:
    script = ScriptResult(
        success=True,
        content="سيناريو مختصر",
        metadata={"topic": "صلاحيات", "provider": "gemini", "duration": "30s"},
    )
    contract = normalize_script_result_for_delegation(script)
    snapshot = contract.to_dict()

    orchestrator = FakeOrchestrator(allowed_scopes={"read:only"})
    decision = orchestrator.evaluate_contract(contract)

    assert decision.allowed is False
    assert "missing_scope:content:generate" in decision.reasons
    assert orchestrator.dispatched == []
    assert contract.to_dict() == snapshot


def test_fake_orchestrator_rejects_duration_and_output_limit_breaches() -> None:
    script = ScriptResult(
        success=True,
        content="أ" * 500,
        metadata={"topic": "حدود", "provider": "gemini", "duration": "300s"},
    )
    contract = normalize_script_result_for_delegation(script)

    orchestrator = FakeOrchestrator(
        allowed_scopes={"content:generate"},
        max_duration_seconds=120,
        max_output_chars=200,
    )
    decision = orchestrator.evaluate_contract(contract)

    assert decision.allowed is False
    assert "duration_exceeds_limit:300s>120s" in decision.reasons
    assert "output_exceeds_limit:500>200" in decision.reasons
    assert orchestrator.dispatched == []


def test_fake_orchestrator_rejects_failed_contract_even_with_scope() -> None:
    script = ScriptResult(
        success=False,
        content="",
        metadata={"topic": "فشل", "provider": "gemini", "duration": "15s"},
    )
    contract = normalize_script_result_for_delegation(script)

    orchestrator = FakeOrchestrator(allowed_scopes={"content:generate"})
    decision = orchestrator.evaluate_contract(contract)

    assert decision.allowed is False
    assert "invalid_contract_status:failed" in decision.reasons
    assert orchestrator.dispatched == []
