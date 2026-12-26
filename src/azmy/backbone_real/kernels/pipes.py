"""Isolated pipes and agent manager connecting kernels to external add-ons via invocations."""
from __future__ import annotations

from dataclasses import dataclass, field
from importlib import import_module
from typing import Any, Callable, Dict, FrozenSet, List, Optional

def _audit():
    import sys
    pkg = sys.modules.get("backbone_agents.kernels")
    inst = getattr(pkg, "audit_kernel", None) if pkg is not None else None
    if inst is not None and hasattr(inst, "record"):
        return inst
    from .audit_kernel import AuditKernel
    return AuditKernel(auto_start=True)

from .base import IsolationError
from .invocations import AgentInvocation


@dataclass(frozen=True)
class AddonSpec:
    """Declarative isolation boundary for a system add-on residing outside kernels."""

    name: str
    module_path: str
    allowed_kernels: FrozenSet[str]
    agent_name: str
    handler: Optional[Callable[[Dict[str, Any]], Any]] = None


class AgentPipeManager:
    """Manages isolated pipes, add-on boundaries, invocations, and system agents."""

    def __init__(self) -> None:
        self._addons: Dict[str, AddonSpec] = {}
        self._agents: Dict[str, Dict[str, Any]] = {}
        self._history: List[AgentInvocation] = []
        self._register_default_addons()

    def _register_default_addons(self) -> None:
        defaults = [
            AddonSpec(
                name="ast_parsers_addon",
                module_path="backbone_agents.ast.parsers",
                allowed_kernels=frozenset({"code"}),
                agent_name="arabic_code_agent",
            ),
            AddonSpec(
                name="image_analyzer_addon",
                module_path="backbone_agents.analyzers.image_analyzer",
                allowed_kernels=frozenset({"vision"}),
                agent_name="arabic_vision_agent",
            ),
            AddonSpec(
                name="domain_catalog_addon",
                module_path="backbone_agents.domain.catalog",
                allowed_kernels=frozenset({"domain"}),
                agent_name="arabic_domain_agent",
            ),
        ]
        for spec in defaults:
            self.register_addon(spec)

    def register_addon(self, spec: AddonSpec) -> None:
        """Registers an isolated add-on and its managing agent."""
        self._addons[spec.name] = spec
        self._agents[spec.agent_name] = {
            "agent_name": spec.agent_name,
            "addon_name": spec.name,
            "allowed_kernels": sorted(spec.allowed_kernels),
            "state": "idle",
            "invocations": 0,
        }
        _audit().record(
            "pipe_registry",
            "register_addon",
            "ok",
            f"addon={spec.name}, agent={spec.agent_name}, kernels={sorted(spec.allowed_kernels)}",
        )

    def list_agents(self) -> Dict[str, Dict[str, Any]]:
        return {k: dict(v) for k, v in self._agents.items()}

    def invoke(
        self,
        source_kernel: str,
        addon_name: str,
        payload: Optional[Dict[str, Any]] = None,
        lazy_import: bool = True,
    ) -> AgentInvocation:
        """Enforces isolation and routes an invocation through a pipe to the add-on's agent."""
        kernel_key = (source_kernel or "").strip().lower()
        data = dict(payload or {})

        if addon_name not in self._addons:
            inv = AgentInvocation(
                source_kernel=kernel_key,
                target_addon=addon_name,
                agent_name="unassigned",
                payload=data,
            ).mark_blocked(f"Unknown add-on '{addon_name}'")
            self._history.append(inv)
            _audit().record("pipe_isolation", "unknown_addon", "denied", inv.error or "")
            raise IsolationError(inv.error or "Unknown add-on")

        spec = self._addons[addon_name]
        inv = AgentInvocation(
            source_kernel=kernel_key,
            target_addon=spec.name,
            agent_name=spec.agent_name,
            payload=data,
        )

        if kernel_key not in spec.allowed_kernels:
            inv.mark_blocked(
                f"Isolation violation: kernel '{kernel_key}' cannot access add-on '{spec.name}' "
                f"(allowed={sorted(spec.allowed_kernels)})"
            )
            self._history.append(inv)
            _audit().record("pipe_isolation", "blocked_cross_kernel", "denied", inv.error or "")
            raise IsolationError(inv.error or "Isolation violation")

        agent_meta = self._agents[spec.agent_name]
        agent_meta["state"] = "running"
        agent_meta["invocations"] = int(agent_meta["invocations"]) + 1

        try:
            if spec.handler is not None:
                output = spec.handler(data)
            elif lazy_import:
                mod = import_module(spec.module_path)
                output = {"module": spec.module_path, "loaded": True, "attrs_count": len(dir(mod))}
            else:
                output = {"module": spec.module_path, "loaded": False}
            inv.mark_ok(output)
            agent_meta["state"] = "ready"
            self._history.append(inv)
            _audit().record(
                "pipe_invocation",
                f"{kernel_key}->{spec.name}",
                "ok",
                f"agent={spec.agent_name}, id={inv.invocation_id}",
            )
            return inv
        except Exception as exc:
            inv.mark_error(str(exc))
            agent_meta["state"] = "error"
            self._history.append(inv)
            _audit().record("pipe_invocation", f"{kernel_key}->{spec.name}", "error", str(exc))
            raise

    def history(self) -> List[Dict[str, Any]]:
        return [item.to_dict() for item in self._history]


pipe_manager = AgentPipeManager()
