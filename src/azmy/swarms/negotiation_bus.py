"""Multi-agent negotiation backed by backbone_agents.negotiation.

Explicit failures:
- Missing backbone_agents -> ImportError at __init__.
- No winner -> SwarmOutcome(ok=False, error=...).
"""

from __future__ import annotations

import importlib
from typing import Any

from .contracts import ContractorBid, SwarmOutcome


def _load_negotiation():
    bus_mod = importlib.import_module("backbone_agents.negotiation.secure_bus")
    net_mod = importlib.import_module("backbone_agents.negotiation.contract_net")
    return bus_mod.SecureNegotiationBus, net_mod.ContractNetManager


class NegotiationSwarms:
    def __init__(self, bus_id: str, bus_secret: bytes, manager_id: str) -> None:
        SecureNegotiationBus, ContractNetManager = _load_negotiation()
        self._bus = SecureNegotiationBus(bus_id, bus_secret)
        self._manager = ContractNetManager(self._bus, manager_id)

    def register_agent(self, agent_id: str, agent_secret: bytes | None = None) -> bool:
        return bool(self._bus.register_agent(agent_id, agent_secret))

    def unregister_agent(self, agent_id: str) -> bool:
        return bool(self._bus.unregister_agent(agent_id))

    def announce_task(
        self,
        task_id: str,
        contractors: list[str],
        requirements: dict[str, Any],
        deadline_seconds: float = 5.0,
    ) -> bool:
        return bool(
            self._manager.announce_task(
                task_id,
                list(contractors),
                dict(requirements),
                deadline_seconds,
            )
        )

    def submit_bid(self, bid: ContractorBid) -> bool:
        return bool(
            self._manager.submit_bid(
                bid.contractor_id,
                bid.task_id,
                bid.cost_score,
                bid.time_score,
                bid.metadata or None,
            )
        )

    def resolve(self, task_id: str) -> SwarmOutcome:
        result = self._manager.process_bids(task_id)
        winner = getattr(result, "winner_id", None)
        bids = int(getattr(result, "bids_received", 0))
        status = str(getattr(result, "status", "unknown"))
        if winner is None:
            return SwarmOutcome(
                task_id=task_id,
                winner_id=None,
                status=status,
                bids_received=bids,
                ok=False,
                error="no winning bid",
            )
        return SwarmOutcome(
            task_id=task_id,
            winner_id=str(winner),
            status=status,
            bids_received=bids,
            ok=True,
        )
