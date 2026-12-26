"""Deterministic consensus: plain/weighted voting, quorum, tie-break."""
from dataclasses import dataclass
from typing import Dict, Mapping, Optional, Sequence

from .event_log import EventLog


@dataclass(frozen=True)
class Decision:
    status: str  # "decided" | "no_quorum"
    winner: Optional[str]
    tally: Dict[str, float]
    tie_broken: bool
    participation: float


class ConsensusEngine:
    def __init__(self, quorum: float = 0.5, priority: Sequence[str] = (),
                 event_log: Optional[EventLog] = None):
        if not 0 < quorum <= 1:
            raise ValueError("quorum must be in (0, 1]")
        self._quorum = quorum
        self._priority = tuple(priority)
        self.log = event_log if event_log is not None else EventLog()

    def decide(self, votes: Mapping[str, str],
               weights: Optional[Mapping[str, float]] = None,
               electorate: Optional[int] = None) -> Decision:
        weights = weights or {}
        n = electorate if electorate is not None else len(votes)
        participation = (len(votes) / n) if n else 0.0
        if not votes or participation < self._quorum:
            d = Decision("no_quorum", None, {}, False, participation)
        else:
            tally: Dict[str, float] = {}
            for voter in sorted(votes):
                w = float(weights.get(voter, 1.0))
                if w < 0:
                    raise ValueError("weights must be non-negative")
                opt = str(votes[voter])
                tally[opt] = tally.get(opt, 0.0) + w
            top = max(tally.values())
            leaders = sorted(o for o, v in tally.items() if v == top)
            tie = len(leaders) > 1
            winner = leaders[0]
            if tie:
                for p in self._priority:
                    if p in leaders:
                        winner = p
                        break
            d = Decision("decided", winner, dict(tally), tie, participation)
        self.log.record("consensus", status=d.status, winner=d.winner,
                        tally=d.tally, tie_broken=d.tie_broken,
                        votes={k: str(votes[k]) for k in sorted(votes)})
        return d
