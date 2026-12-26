"""Cluster Orchestrator — distributed mesh + evolve (v1.3.0).

Roles:
- command: assigns evolve tasks to scouts.
- scout: executes evolve tasks, returns results.
- relay: forwards messages (future).

Protocol: TaskMessage (command -> scout), ResultMessage (scout -> command),
HeartbeatMessage (any -> any).
"""
from __future__ import annotations
import json
import os
import socket
import threading
import time
from typing import Any

from .protocol import TaskMessage, ResultMessage, HeartbeatMessage
from ..mesh.node import MeshNode
from .. import __version__ as _VERSION


class ClusterOrchestrator:
    """Distributed orchestrator over MeshNode.

    Wraps MeshNode for peer discovery + state broadcast, and adds a
    higher-level task/result protocol on top.
    """

    def __init__(self, node_id: str, role: str = "scout", port: int = 9999):
        self.node_id = node_id
        self.role = role
        self.port = port
        self.mesh = MeshNode(node_id=node_id, port=port, role=role)
        self._running = False
        self._heartbeat_thread: threading.Thread | None = None
        self._start_time = time.time()
        self.tasks_done = 0
        self.results: dict[str, ResultMessage] = {}
        self._sock = None  # for direct peer communication

    # --- lifecycle ---

    def start(self) -> bool:
        if not self.mesh.start():
            return False
        self._running = True
        self._heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop, daemon=True
        )
        self._heartbeat_thread.start()
        return True

    def stop(self) -> None:
        self._running = False
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
        self.mesh.stop()

    # --- heartbeat ---

    def _heartbeat_loop(self) -> None:
        while self._running:
            try:
                hb = HeartbeatMessage(
                    node_id=self.node_id,
                    role=self.role,
                    version=_VERSION,
                    uptime=time.time() - self._start_time,
                    tasks_done=self.tasks_done,
                )
                self.mesh.broadcast_state({"heartbeat": hb.to_json()})
            except Exception:
                pass
            time.sleep(5.0)

    # --- discovery ---

    def discover_peers(self, timeout: float = 3.0) -> list[str]:
        return self.mesh.discover(timeout=timeout)

    # --- task assignment (command) ---

    def assign_task(self, project: str, contract: dict, metrics: dict,
                    peer: str, offline: bool = True) -> str:
        """Command: build a TaskMessage and send to a peer (direct UDP)."""
        task = TaskMessage.new(
            project=project,
            contract=contract,
            metrics=metrics,
            from_node=self.node_id,
            to_node=peer,
            offline=offline,
        )
        # Direct UDP send to peer (uses mesh port; assume peer_id == node_id)
        # For simplicity: broadcast the task (peer filters by to_node).
        self.mesh.broadcast_state({"task": task.to_json()})
        return task.task_id

    # --- result collection ---

    def wait_for_results(self, task_ids: list[str], timeout: float = 10.0) -> dict:
        """Command: wait until all task_ids have results or timeout."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            done = [tid for tid in task_ids if tid in self.results]
            if len(done) == len(task_ids):
                break
            time.sleep(0.2)
        return {tid: self.results.get(tid) for tid in task_ids}

    # --- execution (scout) ---

    def execute_task(self, task: TaskMessage) -> ResultMessage:
        """Scout: run evolve on the task's contract, return ResultMessage."""
        from ..evolve.heuristics import analyze
        from ..evolve.analyzer import analyze_with_gemini
        from ..evolve.applier import apply_plan

        try:
            if task.offline:
                plan = analyze(task.contract, task.metrics)
            else:
                plan = analyze_with_gemini(task.contract, task.metrics)
            result = apply_plan(plan, task.contract, dry_run=True, sign=False, force=True)
            res = ResultMessage(
                task_id=task.task_id,
                project=task.project,
                suggestions=[s.to_dict() for s in plan.suggestions],
                applied=result.get("applied", []),
                from_node=self.node_id,
                to_node=task.from_node,
            )
            self.tasks_done += 1
            return res
        except Exception as e:
            return ResultMessage(
                task_id=task.task_id,
                project=task.project,
                error=str(e),
                from_node=self.node_id,
                to_node=task.from_node,
            )

    # --- status ---

    def status(self) -> dict:
        return {
            "node_id": self.node_id,
            "role": self.role,
            "port": self.port,
            "uptime": time.time() - self._start_time,
            "tasks_done": self.tasks_done,
            "peers": list(self.mesh.peers.keys()),
            "results_count": len(self.results),
        }
