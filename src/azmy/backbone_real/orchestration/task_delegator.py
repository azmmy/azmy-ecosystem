"""
Task Delegation Protocol
بروتوكول تفويض المهام: مطابقة المهام مع الوكلاء المناسبين وتتبع الحالة.
Zero external dependencies. Strictly lazy-loaded.
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
from .agent_registry import AgentRegistry

@dataclass
class Task:
    task_id: str
    description: str
    required_capabilities: List[str]
    status: str = "pending"  # pending, assigned, completed, failed
    assigned_agent_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    result: Optional[Any] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id, "description": self.description,
            "required_capabilities": self.required_capabilities, "status": self.status,
            "assigned_agent_id": self.assigned_agent_id,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "result": self.result, "metadata": self.metadata
        }

class TaskDelegator:
    def __init__(self, registry: AgentRegistry):
        self.registry = registry
        self._tasks: Dict[str, Task] = {}

    def generate_task_id(self, description: str) -> str:
        return hashlib.sha256(f"task:{description}:{datetime.now().isoformat()}".encode()).hexdigest()[:16]

    def create_task(
        self,
        description: str,
        required_capabilities: List[str],
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Task:
        task = Task(
            task_id=self.generate_task_id(description),
            description=description,
            required_capabilities=required_capabilities,
            metadata=metadata or {},
        )
        self._tasks[task.task_id] = task
        return task

    def delegate_task(self, task_id: str) -> Optional[str]:
        if task_id not in self._tasks:
            raise ValueError(f"Task {task_id} not found")

        task = self._tasks[task_id]
        if task.status != "pending":
            raise ValueError(f"Task {task_id} is already {task.status}")

        best_agent = self.registry.get_best_agent(task.required_capabilities)
        if not best_agent:
            task.status = "failed"
            task.result = "No available agent with required capabilities"
            return None

        task.assigned_agent_id = best_agent.agent_id
        task.status = "assigned"
        self.registry.update_status(best_agent.agent_id, "busy", load=min(1.0, best_agent.current_load + 0.2))
        return best_agent.agent_id

    def complete_task(self, task_id: str, result: Any) -> None:
        if task_id not in self._tasks:
            raise ValueError(f"Task {task_id} not found")

        task = self._tasks[task_id]
        task.status = "completed"
        task.result = result
        task.completed_at = datetime.now()

        if task.assigned_agent_id:
            agent = self.registry._agents.get(task.assigned_agent_id)
            if agent:
                new_load = max(0.0, agent.current_load - 0.2)
                self.registry.update_status(task.assigned_agent_id, "idle", load=new_load)

    def get_task_statistics(self) -> Dict[str, Any]:
        total = len(self._tasks)
        return {
            "total_tasks": total,
            "pending": sum(1 for t in self._tasks.values() if t.status == "pending"),
            "assigned": sum(1 for t in self._tasks.values() if t.status == "assigned"),
            "completed": sum(1 for t in self._tasks.values() if t.status == "completed"),
            "failed": sum(1 for t in self._tasks.values() if t.status == "failed")
        }
