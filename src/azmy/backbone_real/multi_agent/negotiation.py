"""Bounded negotiation: always ends in agreement, rejection or deadlock."""
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional

from .consensus import ConsensusEngine
from .event_log import EventLog

Responder = Callable[[Dict[str, Any]], Dict[str, Any]]


@dataclass(frozen=True)
class Outcome:
    status: str  # "agreed" | "rejected" | "deadlock"
    terms: Optional[Any]
    rounds: int
    resolved_by: str  # "agreement" | "consensus" | "none"


class Negotiation:
    def __init__(self, max_rounds: int = 5, event_log: Optional[EventLog] = None,
                 arbiter: Optional[ConsensusEngine] = None):
        if max_rounds < 1:
            raise ValueError("max_rounds must be >= 1")
        self._max = max_rounds
        self.log = event_log if event_log is not None else EventLog()
        self._arbiter = arbiter

    def run(self, proposer: Responder, responder: Responder, opening: Any,
            arbiters: Optional[Dict[str, str]] = None) -> Outcome:
        terms, speaker, other = opening, proposer, responder
        for rnd in range(1, self._max + 1):
            reply = speaker({"round": rnd, "terms": terms})
            action = reply.get("action") if isinstance(reply, dict) else None
            self.log.record("negotiation", round=rnd, action=action)
            if action == "accept":
                return Outcome("agreed", terms, rnd, "agreement")
            if action == "reject":
                return Outcome("rejected", None, rnd, "none")
            if action == "counter":
                terms = reply.get("terms")
            speaker, other = other, speaker
        if self._arbiter is not None and arbiters:
            d = self._arbiter.decide(arbiters)
            self.log.record("negotiation_arbitrated", winner=d.winner, status=d.status)
            if d.status == "decided":
                return Outcome("agreed", d.winner, self._max, "consensus")
        self.log.record("negotiation_deadlock", rounds=self._max)
        return Outcome("deadlock", None, self._max, "none")
