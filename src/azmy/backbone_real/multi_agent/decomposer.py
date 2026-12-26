"""Task decomposition into ordered subtasks (deterministic topological sort)."""
from dataclasses import dataclass
from typing import Dict, List, Sequence


class CyclicDependencyError(ValueError):
    pass


@dataclass(frozen=True)
class SubTask:
    id: str
    description: str = ""
    depends_on: tuple = ()
    agent: str = ""


class TaskDecomposer:
    def decompose(self, specs: Sequence[dict]) -> List[SubTask]:
        tasks: Dict[str, SubTask] = {}
        for s in specs:
            if "id" not in s:
                raise ValueError("task spec missing 'id'")
            tid = s["id"]
            if tid in tasks:
                raise ValueError(f"duplicate task id: {tid}")
            tasks[tid] = SubTask(tid, s.get("description", ""),
                                 tuple(s.get("depends_on", ())), s.get("agent", ""))
        for t in tasks.values():
            for d in t.depends_on:
                if d not in tasks:
                    raise ValueError(f"unknown dependency: {d} (task {t.id})")
        indeg = {i: len(t.depends_on) for i, t in tasks.items()}
        children: Dict[str, List[str]] = {i: [] for i in tasks}
        for t in tasks.values():
            for d in t.depends_on:
                children[d].append(t.id)
        ready = sorted(i for i, n in indeg.items() if n == 0)
        order: List[SubTask] = []
        while ready:
            cur = ready.pop(0)
            order.append(tasks[cur])
            for c in children[cur]:
                indeg[c] -= 1
                if indeg[c] == 0:
                    ready.append(c)
            ready.sort()
        if len(order) != len(tasks):
            raise CyclicDependencyError("cyclic dependency detected")
        return order
