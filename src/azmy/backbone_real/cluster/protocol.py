"""Cluster protocol — messages exchanged between nodes (v1.3.0).

Messages:
- TaskMessage: command -> scout (evolve task)
- ResultMessage: scout -> command (evolve result)
- HeartbeatMessage: any -> any (state broadcast)
"""
from __future__ import annotations
import json
import time
import uuid
from dataclasses import dataclass, field, asdict
from typing import Any


@dataclass
class TaskMessage:
    """Command -> scout: run evolve on a project."""
    task_id: str
    project: str
    contract: dict
    metrics: dict
    offline: bool = True
    from_node: str = ""
    to_node: str = ""
    created_at: float = field(default_factory=time.time)

    def to_json(self) -> str:
        d = asdict(self)
        d["type"] = "task"
        return json.dumps(d, ensure_ascii=False)

    @classmethod
    def from_json(cls, s: str) -> "TaskMessage":
        d = json.loads(s)
        return cls(
            task_id=d["task_id"],
            project=d["project"],
            contract=d["contract"],
            metrics=d["metrics"],
            offline=d.get("offline", True),
            from_node=d.get("from_node", ""),
            to_node=d.get("to_node", ""),
            created_at=d.get("created_at", time.time()),
        )

    @classmethod
    def new(cls, project: str, contract: dict, metrics: dict, **kw) -> "TaskMessage":
        return cls(
            task_id=str(uuid.uuid4()),
            project=project,
            contract=contract,
            metrics=metrics,
            **kw,
        )


@dataclass
class ResultMessage:
    """Scout -> command: evolve result."""
    task_id: str
    project: str
    suggestions: list[dict] = field(default_factory=list)
    applied: list[dict] = field(default_factory=list)
    error: str = ""
    from_node: str = ""
    to_node: str = ""
    created_at: float = field(default_factory=time.time)

    def to_json(self) -> str:
        d = asdict(self)
        d["type"] = "result"
        return json.dumps(d, ensure_ascii=False)

    @classmethod
    def from_json(cls, s: str) -> "ResultMessage":
        d = json.loads(s)
        return cls(
            task_id=d["task_id"],
            project=d["project"],
            suggestions=d.get("suggestions", []),
            applied=d.get("applied", []),
            error=d.get("error", ""),
            from_node=d.get("from_node", ""),
            to_node=d.get("to_node", ""),
            created_at=d.get("created_at", time.time()),
        )


@dataclass
class HeartbeatMessage:
    """Any -> any: node state."""
    node_id: str
    role: str
    version: str
    uptime: float
    tasks_done: int = 0
    created_at: float = field(default_factory=time.time)

    def to_json(self) -> str:
        d = asdict(self)
        d["type"] = "heartbeat"
        return json.dumps(d, ensure_ascii=False)

    @classmethod
    def from_json(cls, s: str) -> "HeartbeatMessage":
        d = json.loads(s)
        return cls(
            node_id=d["node_id"],
            role=d["role"],
            version=d["version"],
            uptime=d["uptime"],
            tasks_done=d.get("tasks_done", 0),
            created_at=d.get("created_at", time.time()),
        )
