"""Coordinator: sequential, deterministic, failure-isolated execution."""
from typing import Any, Dict, Mapping, Optional, Sequence

from .bus import MessageBus
from .consensus import ConsensusEngine, Decision
from .decomposer import TaskDecomposer
from .event_log import EventLog
from .resilience import call_with_timeout


class MultiAgentCoordinator:
    def __init__(self, bus=None, event_log=None, decomposer=None, consensus=None,
                 timeout=None, breaker=None):
        self.timeout = timeout
        self.breaker = breaker
        self.bus = bus if bus is not None else MessageBus()
        self.log = event_log if event_log is not None else EventLog()
        self.decomposer = decomposer if decomposer is not None else TaskDecomposer()
        self.consensus = (consensus if consensus is not None
                          else ConsensusEngine(event_log=self.log))

    def _dispatch(self, agent: str, payload: dict):
        from .resilience import CircuitOpen
        if self.breaker is not None and not self.breaker.allow(agent):
            raise CircuitOpen(f"circuit open for agent: {agent}")
        try:
            if self.timeout is None:
                value = self.bus.send(agent, payload)
            else:
                value = call_with_timeout(self.bus.send, (agent, payload), self.timeout)
        except Exception:
            if self.breaker is not None:
                self.breaker.record_failure(agent)
            raise
        if self.breaker is not None:
            self.breaker.record_success(agent)
        return value

    def register_agent(self, name: str, handler) -> None:
        self.bus.register(name, handler)

    def run(self, specs: Sequence[dict]) -> Dict[str, Dict[str, Any]]:
        results: Dict[str, Dict[str, Any]] = {}
        for t in self.decomposer.decompose(specs):
            failed = [d for d in t.depends_on if not results[d]["ok"]]
            if failed:
                results[t.id] = {"ok": False,
                                 "error": "skipped: dependency failed: " + ",".join(failed)}
                self.log.record("task_skipped", task=t.id, failed=failed)
                continue
            payload = {"type": "task", "task": t.id, "description": t.description,
                       "inputs": {d: results[d]["value"] for d in t.depends_on}}
            try:
                value = self._dispatch(t.agent, payload)
            except Exception as e:
                results[t.id] = {"ok": False, "error": f"{type(e).__name__}: {e}"}
                self.log.record("task_failed", task=t.id, agent=t.agent, error=str(e))
            else:
                results[t.id] = {"ok": True, "value": value}
                self.log.record("task_done", task=t.id, agent=t.agent)
        return results

    def decide(self, agents: Sequence[str], payload: dict,
               weights: Optional[Mapping[str, float]] = None) -> Decision:
        votes: Dict[str, str] = {}
        for name in sorted(agents):
            try:
                votes[name] = self._dispatch(name, {"type": "vote", **payload})
            except Exception as e:
                self.log.record("vote_failed", agent=name, error=str(e))
        return self.consensus.decide(votes, weights, electorate=len(agents))
