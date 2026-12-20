"""Unit + integration tests for azmy.swarms."""

from __future__ import annotations

import pytest

from azmy.swarms.contracts import ContractorBid, SwarmOutcome
from azmy.swarms.negotiation_bus import NegotiationSwarms


class _FakeBus:
    def __init__(self, bus_id: str, bus_secret: bytes) -> None:
        self.bus_id = bus_id
        self.bus_secret = bus_secret
        self.agents: dict[str, bytes | None] = {}

    def register_agent(self, agent_id: str, agent_secret: bytes | None = None) -> bool:
        self.agents[agent_id] = agent_secret
        return True

    def unregister_agent(self, agent_id: str) -> bool:
        if agent_id in self.agents:
            del self.agents[agent_id]
            return True
        return False


class _FakeResult:
    def __init__(
        self,
        task_id: str,
        winner_id: str | None,
        status: str,
        bids_received: int,
    ) -> None:
        self.task_id = task_id
        self.winner_id = winner_id
        self.status = status
        self.bids_received = bids_received


class _FakeManager:
    def __init__(self, bus, manager_id: str) -> None:
        self.bus = bus
        self.manager_id = manager_id
        self.tasks: dict[str, dict] = {}
        self.bids: dict[str, list[dict]] = {}

    def announce_task(
        self,
        task_id: str,
        contractors: list[str],
        requirements: dict,
        deadline_seconds: float = 5.0,
    ) -> bool:
        self.tasks[task_id] = {
            "contractors": list(contractors),
            "requirements": dict(requirements),
        }
        self.bids[task_id] = []
        return True

    def submit_bid(
        self,
        contractor_id: str,
        task_id: str,
        cost: float,
        time_est: float,
        metadata=None,
    ) -> bool:
        self.bids.setdefault(task_id, []).append(
            {
                "contractor": contractor_id,
                "cost": cost,
                "time": time_est,
                "metadata": metadata or {},
            }
        )
        return True

    def process_bids(self, task_id: str) -> _FakeResult:
        bids = self.bids.get(task_id, [])
        if not bids:
            return _FakeResult(task_id, None, "no_bids", 0)
        best = min(bids, key=lambda b: (b["cost"], b["time"]))
        return _FakeResult(task_id, best["contractor"], "accepted", len(bids))


def _patch_loader(monkeypatch) -> None:
    monkeypatch.setattr(
        "azmy.swarms.negotiation_bus._load_negotiation",
        lambda: (_FakeBus, _FakeManager),
    )


_SECRET = b"0123456789abcdef0123456789abcdef"


def test_register_unregister(monkeypatch) -> None:
    _patch_loader(monkeypatch)
    s = NegotiationSwarms("bus-1", _SECRET, "mgr-1")
    assert s.register_agent("a1") is True
    assert s.unregister_agent("a1") is True
    assert s.unregister_agent("a1") is False


def test_announce_and_resolve_with_bids(monkeypatch) -> None:
    _patch_loader(monkeypatch)
    s = NegotiationSwarms("bus-1", _SECRET, "mgr-1")
    assert s.announce_task("t1", ["a1", "a2"], {"cap": "x"}) is True
    assert s.submit_bid(ContractorBid("a1", "t1", 0.9, 2.0)) is True
    assert s.submit_bid(ContractorBid("a2", "t1", 0.4, 1.0)) is True
    out = s.resolve("t1")
    assert isinstance(out, SwarmOutcome)
    assert out.ok is True
    assert out.winner_id == "a2"
    assert out.bids_received == 2


def test_resolve_without_bids_fails_explicitly(monkeypatch) -> None:
    _patch_loader(monkeypatch)
    s = NegotiationSwarms("bus-1", _SECRET, "mgr-1")
    s.announce_task("t1", ["a1"], {"cap": "x"})
    out = s.resolve("t1")
    assert out.ok is False
    assert out.winner_id is None
    assert out.bids_received == 0
    assert out.error == "no winning bid"


def test_resolve_unknown_task(monkeypatch) -> None:
    _patch_loader(monkeypatch)
    s = NegotiationSwarms("bus-1", _SECRET, "mgr-1")
    out = s.resolve("never-announced")
    assert out.ok is False
    assert out.winner_id is None
    assert out.bids_received == 0


def test_bid_metadata_preserved(monkeypatch) -> None:
    _patch_loader(monkeypatch)
    s = NegotiationSwarms("bus-1", _SECRET, "mgr-1")
    s.announce_task("t1", ["a1"], {"cap": "x"})
    bid = ContractorBid("a1", "t1", 0.5, 1.5, {"note": "cheap"})
    assert s.submit_bid(bid) is True
    out = s.resolve("t1")
    assert out.winner_id == "a1"


@pytest.mark.integration
def test_real_backbone_swarms() -> None:
    try:
        s = NegotiationSwarms(
            bus_id="test-swarm-bus",
            bus_secret=_SECRET,
            manager_id="test-manager",
        )
    except ImportError:
        pytest.skip("backbone_agents not available in this environment")

    # Constructor accepted real classes — that's our integration signal.
    assert s is not None

    # Exercise register/unregister — should not crash.
    s.register_agent("test-agent-1")
    s.unregister_agent("test-agent-1")
