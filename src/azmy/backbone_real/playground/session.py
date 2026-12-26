import time
from typing import Any, Callable, Dict, List


class Playground:
    def __init__(self) -> None:
        self.registry: Dict[str, Callable[[str], Any]] = {
            "code-agent-v1": lambda task: f"[v1] result for: {task}",
            "code-agent-v2": lambda task: f"[v2-optimized] result for: {task}",
        }
        self.active_agent: str | None = None

    def register_agent(self, agent_id: str, runner: Callable[[str], Any]) -> None:
        self.registry[agent_id] = runner

    def load_agent(self, agent_id: str) -> None:
        if agent_id not in self.registry:
            raise KeyError(f"Agent {agent_id} not found")
        self.active_agent = agent_id

    def execute(self, task: str, agent_id: str | None = None) -> Dict[str, Any]:
        target = agent_id or self.active_agent
        if not target or target not in self.registry:
            raise ValueError("No valid agent loaded or specified")
        t0 = time.perf_counter()
        output = self.registry[target](task)
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 3)
        return {"agent_id": target, "task": task, "output": output, "latency_ms": elapsed_ms}

    def compare_agents(self, agents: List[str], task: str) -> List[Dict[str, Any]]:
        return [self.execute(task, agent_id=aid) for aid in agents]
