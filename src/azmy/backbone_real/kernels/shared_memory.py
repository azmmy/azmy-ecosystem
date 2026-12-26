from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .base import IsolationError
from .pipes import AgentPipeManager


@dataclass
class MemoryEntry:
    """عنصر محفوظ في الذاكرة المشتركة مع قائمة الوكلاء المسموح لهم."""

    key: str
    value: Any
    owner_agent: str
    source_kernel: str
    allowed_agents: set[str] = field(default_factory=set)


class SharedAgentMemory:
    """ذاكرة مشتركة معزولة بين الوكلاء والملحقات تحت رقابة AgentPipeManager."""

    def __init__(self, pipe_manager: AgentPipeManager | None = None) -> None:
        self.pipe_manager = pipe_manager
        self._entries: dict[str, MemoryEntry] = {}

    def _validate_accessor(self, agent_id: str, source_kernel: str | None = None) -> None:
        if not agent_id or not isinstance(agent_id, str):
            raise IsolationError("Agent identifier is required for shared memory access.")

        if self.pipe_manager is not None:
            addons = getattr(self.pipe_manager, "_addons", None)
            if not isinstance(addons, dict):
                addons = getattr(self.pipe_manager, "addons", {})
            if isinstance(addons, dict) and agent_id in addons:
                spec = addons[agent_id]
                allowed_kernels = getattr(spec, "allowed_kernels", None)
                if source_kernel is not None and allowed_kernels is not None:
                    if source_kernel not in allowed_kernels:
                        raise IsolationError(
                            f"Kernel '{source_kernel}' is not allowed for addon '{agent_id}'."
                        )

    def share(
        self,
        agent_id: str,
        key: str,
        value: Any,
        allowed_agents: list[str] | set[str] | tuple[str, ...],
        source_kernel: str = "brain",
    ) -> MemoryEntry:
        self._validate_accessor(agent_id=agent_id, source_kernel=source_kernel)
        permitted = set(allowed_agents)
        permitted.add(agent_id)
        entry = MemoryEntry(
            key=key,
            value=value,
            owner_agent=agent_id,
            source_kernel=source_kernel,
            allowed_agents=permitted,
        )
        self._entries[key] = entry
        return entry

    def get(
        self,
        agent_id: str,
        key: str,
        source_kernel: str | None = None,
    ) -> Any:
        self._validate_accessor(agent_id=agent_id, source_kernel=source_kernel)
        entry = self._entries.get(key)
        if entry is None:
            raise KeyError(f"Shared memory key not found: {key}")
        if agent_id not in entry.allowed_agents:
            raise IsolationError(
                f"Agent '{agent_id}' is not authorized to read shared key '{key}'."
            )
        return entry.value

    def revoke(self, agent_id: str, key: str, target_agent: str) -> None:
        self._validate_accessor(agent_id=agent_id)
        entry = self._entries.get(key)
        if entry is None:
            raise KeyError(f"Shared memory key not found: {key}")
        if agent_id != entry.owner_agent:
            raise IsolationError(
                f"Only owner '{entry.owner_agent}' can revoke access to key '{key}'."
            )
        if target_agent == entry.owner_agent:
            raise IsolationError("Cannot revoke access from the key owner.")
        entry.allowed_agents.discard(target_agent)
