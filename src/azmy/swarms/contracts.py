"""Contracts for multi-agent negotiation (backed by backbone_agents.negotiation)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class ContractorBid:
    contractor_id: str
    task_id: str
    cost_score: float
    time_score: float
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SwarmOutcome:
    task_id: str
    winner_id: str | None
    status: str
    bids_received: int
    ok: bool
    error: str | None = None


class SwarmContract(Protocol):
    def register_agent(
        self, agent_id: str, agent_secret: bytes | None = None
    ) -> bool: ...
    def unregister_agent(self, agent_id: str) -> bool: ...

    def announce_task(
        self,
        task_id: str,
        contractors: list[str],
        requirements: dict[str, Any],
        deadline_seconds: float = 5.0,
    ) -> bool: ...
    def submit_bid(self, bid: ContractorBid) -> bool: ...
    def resolve(self, task_id: str) -> SwarmOutcome: ...
