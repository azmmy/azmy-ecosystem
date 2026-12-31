"""Unified API gateway enforcing agent permissions, kernel isolation, and monitoring."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
import time
from typing import Any

from .base import IsolationError
from .addon_registry import AddonIsolationRegistry
from .behavior_monitor import AgentBehaviorMonitor
from .flow_tracer import FlowTracer
from .pipes import AgentPipeManager
from .semantic_cache import SemanticCache
from .shared_memory import SharedAgentMemory


def _normalize_kernel(kernel: Any) -> str:
    value = getattr(kernel, "value", kernel)
    norm = str(value).strip()
    if not norm:
        raise IsolationError("Kernel identifier must be a non-empty string.")
    return norm


@dataclass
class GatewayRequest:
    """طلب موحد موجّه إلى بوابة الوكلاء والأنوية."""

    request_id: str
    agent_id: str
    kernel: Any
    action: str
    payload: dict[str, Any] = field(default_factory=dict)
    required_permissions: frozenset[str] = field(default_factory=frozenset)
    use_cache: bool = False
    cache_query: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class GatewayResponse:
    """استجابة موحدة صادرة عن البوابة مع حالة التنفيذ والمقاييس."""

    request_id: str
    agent_id: str
    kernel: str
    action: str
    status: str
    data: Any = None
    error: str | None = None
    from_cache: bool = False
    duration_ms: float = 0.0


class AgentAPIGateway:
    """بوابة موحدة لإدارة استدعاءات الوكلاء والتحقق من الصلاحيات وقواعد العزل."""

    def __init__(
        self,
        *,
        pipe_manager: AgentPipeManager | None = None,
        behavior_monitor: AgentBehaviorMonitor | None = None,
        flow_tracer: FlowTracer | None = None,
        shared_memory: SharedAgentMemory | None = None,
        semantic_cache: SemanticCache | None = None,
        addon_registry: AddonIsolationRegistry | None = None,
        default_permissions: (
            dict[str, set[str] | frozenset[str] | Iterable[str]] | None
        ) = None,
        strict_registered_agents: bool = False,
    ) -> None:
        self.pipe_manager = pipe_manager
        self.behavior_monitor = behavior_monitor
        self.flow_tracer = flow_tracer
        self.shared_memory = shared_memory
        self.semantic_cache = semantic_cache
        self.addon_registry = addon_registry
        self.strict_registered_agents = strict_registered_agents

        self._routes: dict[str, Callable[[GatewayRequest], Any]] = {}
        self._agent_permissions: dict[str, set[str]] = {}
        self._denied_requests = 0
        self._served_requests = 0

        if default_permissions:
            for agent_id, perms in default_permissions.items():
                self.grant_permissions(agent_id, perms)

    def register_handler(
        self, action: str, handler: Callable[[GatewayRequest], Any]
    ) -> None:
        if not action or not action.strip():
            raise ValueError("action must be a non-empty string")
        self._routes[action.strip()] = handler

    def grant_permissions(
        self,
        agent_id: str,
        permissions: Iterable[str],
    ) -> set[str]:
        if not agent_id or not agent_id.strip():
            raise ValueError("agent_id must be a non-empty string")
        current = self._agent_permissions.setdefault(agent_id.strip(), set())
        for perm in permissions:
            if perm and str(perm).strip():
                current.add(str(perm).strip())
        return set(current)

    def revoke_permissions(
        self,
        agent_id: str,
        permissions: Iterable[str] | None = None,
    ) -> None:
        key = agent_id.strip()
        if key not in self._agent_permissions:
            return
        if permissions is None:
            del self._agent_permissions[key]
            return
        for perm in permissions:
            self._agent_permissions[key].discard(str(perm).strip())

    def _get_registered_addon_spec(self, agent_id: str) -> Any | None:
        if self.pipe_manager is None:
            return None
        addons = getattr(self.pipe_manager, "_addons", None)
        if not isinstance(addons, dict):
            addons = getattr(self.pipe_manager, "addons", {})
        if isinstance(addons, dict):
            return addons.get(agent_id)
        return None

    def _resolve_addon_id(self, req: GatewayRequest) -> str | None:
        raw_id = req.metadata.get("addon_id") or req.payload.get("addon_id")
        if isinstance(raw_id, str) and raw_id.strip():
            return raw_id.strip()
        if self.addon_registry is not None and (
            req.agent_id in self.addon_registry._addons
            or req.agent_id in self.addon_registry._revoked
        ):
            return req.agent_id
        return None

    def _record_audit_event(
        self,
        req: GatewayRequest,
        kernel: str,
        *,
        status: str,
        reason: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        if self.shared_memory is None:
            return
        record = {
            "request_id": req.request_id,
            "agent_id": req.agent_id,
            "kernel": kernel,
            "action": req.action,
            "status": status,
            "reason": reason,
            **(extra or {}),
        }
        allowed = {req.agent_id}
        if req.metadata.get("audit_readers"):
            readers = req.metadata["audit_readers"]
            if isinstance(readers, (list, set, tuple)):
                allowed.update(str(r) for r in readers if str(r).strip())
        try:
            self.shared_memory.share(
                agent_id=req.agent_id,
                key=f"audit:{req.request_id}",
                value=record,
                allowed_agents=sorted(allowed),
                source_kernel=kernel,
            )
        except Exception:
            pass

    def _trace_addon_if_possible(
        self,
        req: GatewayRequest,
        norm_kernel: str,
        addon_id: str | None,
        payload_data: dict[str, Any],
    ) -> tuple[bool, Any]:
        if self.flow_tracer is None or not addon_id:
            return False, None
        has_pipe_addon = (
            self.pipe_manager is not None
            and isinstance(getattr(self.pipe_manager, "_addons", None), dict)
            and addon_id in self.pipe_manager._addons
        )
        if not has_pipe_addon:
            return False, None
        result = self.flow_tracer.invoke_and_trace(
            task_id=req.request_id,
            source_kernel=norm_kernel,
            addon_name=addon_id,
            payload=payload_data,
            metadata=dict(req.metadata),
        )
        return True, result

    def _authorize_request(self, req: GatewayRequest) -> str:
        if (
            not req.agent_id
            or not isinstance(req.agent_id, str)
            or not req.agent_id.strip()
        ):
            self._denied_requests += 1
            raise IsolationError("Agent identifier is required for gateway requests.")

        if (
            not req.action
            or not isinstance(req.action, str)
            or not req.action.strip()
        ):
            self._denied_requests += 1
            raise ValueError("Gateway request action must be a non-empty string.")

        norm_kernel = _normalize_kernel(req.kernel)
        addon_spec = self._get_registered_addon_spec(req.agent_id)

        if (
            self.strict_registered_agents
            and addon_spec is None
            and req.agent_id not in self._agent_permissions
        ):
            self._denied_requests += 1
            raise IsolationError(
                f"Agent '{req.agent_id}' is not registered or authorized in gateway."
            )

        if addon_spec is not None:
            allowed_kernels = getattr(addon_spec, "allowed_kernels", None)
            if allowed_kernels is not None and norm_kernel not in allowed_kernels:
                self._denied_requests += 1
                raise IsolationError(
                    f"Kernel '{norm_kernel}' is not allowed for addon '{req.agent_id}'."
                )

        if (
            self.behavior_monitor is not None
            and self.behavior_monitor.is_quarantined(req.agent_id)
        ):
            self._denied_requests += 1
            raise IsolationError(
                f"Agent '{req.agent_id}' is quarantined and blocked by gateway."
            )

        # التحقق التلقائي من صلاحيات الإضافة وعزل الأنوية عبر AddonIsolationRegistry
        addon_id = self._resolve_addon_id(req)
        addon_perms: set[str] = set()
        if self.addon_registry is not None and addon_id is not None:
            try:
                addon_spec, _ = self.addon_registry._check_access(
                    addon_id,
                    norm_kernel,
                    required_permissions=req.required_permissions,
                )
                addon_perms = set(getattr(addon_spec, "permissions", ()) or ())
            except IsolationError as exc:
                self._denied_requests += 1
                self._record_audit_event(req, norm_kernel, status="denied", reason=str(exc))
                raise

        # التحقق من الصلاحيات المطلوبة للطلب
        needed_perms = set(req.required_permissions)
        if needed_perms:
            granted = (
                set(self._agent_permissions.get(req.agent_id, set())) | addon_perms
            )
            if "*" not in granted and not needed_perms.issubset(granted):
                self._denied_requests += 1
                missing = sorted(needed_perms - granted)
                reason = f"missing_permissions:{missing}"
                self._record_audit_event(req, norm_kernel, status="denied", reason=reason)
                raise IsolationError(
                    f"Agent '{req.agent_id}' lacks required permissions {missing} for action '{req.action}'."
                )

        return norm_kernel

    def dispatch(self, req: GatewayRequest) -> GatewayResponse:
        norm_kernel = self._authorize_request(req)
        start = time.perf_counter()

        # فحص الذاكرة الدلالية عند التفعيل
        if req.use_cache and self.semantic_cache is not None:
            query_text = req.cache_query or str(req.payload.get("query", req.action))
            cached = self.semantic_cache.lookup(
                query_text,
                agent_id=req.agent_id,
                kernel=norm_kernel,
                strict_isolation=True,
            )
            if cached is not None:
                entry, _score = cached
                duration_ms = (time.perf_counter() - start) * 1000.0
                self._served_requests += 1
                return GatewayResponse(
                    request_id=req.request_id,
                    agent_id=req.agent_id,
                    kernel=norm_kernel,
                    action=req.action,
                    status="ok",
                    data=entry.value,
                    from_cache=True,
                    duration_ms=duration_ms,
                )

        handler = self._routes.get(req.action.strip())
        addon_id = self._resolve_addon_id(req)
        payload_data = dict(req.payload.get("payload", req.payload))
        if handler is None and self.addon_registry is not None and addon_id is not None:
            registry = self.addon_registry
            perms = req.required_permissions
            def _invoke_addon(_r, _aid=addon_id, _k=norm_kernel, _p=payload_data, _perms=perms):
                return registry.invoke(_aid, _k, _p, required_permissions=_perms)
            handler = _invoke_addon
        if (
            handler is None
            and self.pipe_manager is not None
            and addon_id is not None
            and isinstance(getattr(self.pipe_manager, "_addons", None), dict)
            and addon_id in self.pipe_manager._addons
        ):
            registry = self.addon_registry
            pipe_mgr = self.pipe_manager
            def _invoke_addon_default(
                _r, _aid=addon_id, _k=norm_kernel, _p=payload_data
            ):
                return pipe_mgr.invoke(_k, _aid, _p)  # type: ignore[union-attr]
            handler = _invoke_addon_default
        if handler is None:
            raise KeyError(f"No handler registered for gateway action '{req.action}'.")

        payload_for_addon = dict(req.payload.get("payload", req.payload))
        try:
            traced, traced_data = self._trace_addon_if_possible(
                req, norm_kernel, addon_id, payload_for_addon
            )
            data = traced_data if traced else handler(req)
        except IsolationError as exc:
            self._denied_requests += 1
            self._record_audit_event(req, norm_kernel, status="denied", reason=str(exc))
            raise
        except Exception as exc:
            duration_ms = (time.perf_counter() - start) * 1000.0
            self._record_audit_event(
                req,
                norm_kernel,
                status="error",
                reason=f"{type(exc).__name__}:{exc}",
                extra={"duration_ms": duration_ms},
            )
            if self.behavior_monitor is not None:
                try:
                    self.behavior_monitor.detect_anomaly(
                        req.agent_id,
                        action=f"gateway:{req.action}",
                        metrics={
                            "error": True,
                            "duration_ms": duration_ms,
                            "error_type": type(exc).__name__,
                        },
                    )
                except IsolationError:
                    pass
            return GatewayResponse(
                request_id=req.request_id,
                agent_id=req.agent_id,
                kernel=norm_kernel,
                action=req.action,
                status="error",
                error=str(exc),
                duration_ms=duration_ms,
            )

        duration_ms = (time.perf_counter() - start) * 1000.0
        if self.behavior_monitor is not None:
            self.behavior_monitor.detect_anomaly(
                req.agent_id,
                action=f"gateway:{req.action}",
                metrics={"duration_ms": duration_ms, "error": False},
            )

        if req.use_cache and self.semantic_cache is not None:
            query_text = req.cache_query or str(req.payload.get("query", req.action))
            self.semantic_cache.store(
                query_text,
                data,
                agent_id=req.agent_id,
                kernel=norm_kernel,
            )

        self._served_requests += 1
        self._record_audit_event(
            req,
            norm_kernel,
            status="allowed",
            extra={"duration_ms": duration_ms, "addon_id": addon_id},
        )
        return GatewayResponse(
            request_id=req.request_id,
            agent_id=req.agent_id,
            kernel=norm_kernel,
            action=req.action,
            status="ok",
            data=data,
            from_cache=False,
            duration_ms=duration_ms,
        )

    def metrics(self) -> dict[str, int]:
        return {
            "routes": len(self._routes),
            "served": self._served_requests,
            "denied": self._denied_requests,
        }
