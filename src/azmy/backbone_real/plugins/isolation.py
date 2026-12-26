from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict

from .capabilities import CapabilityVerifier, KernelCapability


@dataclass
class AddonExecutionContext:
    addon_id: str
    kernel_id: str
    granted_capabilities: frozenset[KernelCapability]
    verifier: CapabilityVerifier
    _scoped_state: Dict[str, Any] = field(default_factory=dict)
    _emitted_events: list[tuple[str, Dict[str, Any]]] = field(default_factory=list)

    def require(self, capability: KernelCapability) -> None:
        self.verifier.assert_allowed(
            addon_id=self.addon_id,
            kernel_id=self.kernel_id,
            granted=self.granted_capabilities,
            capability=capability,
        )

    def set_state(self, key: str, value: Any) -> None:
        self.require(KernelCapability.READ_CONTEXT)
        self._scoped_state[key] = value

    def get_state(self, key: str, default: Any = None) -> Any:
        self.require(KernelCapability.READ_CONTEXT)
        return self._scoped_state.get(key, default)

    def emit_event(self, event_name: str, payload: Dict[str, Any] | None = None) -> None:
        self.require(KernelCapability.EMIT_EVENTS)
        self._emitted_events.append((event_name, dict(payload or {})))

    @property
    def emitted_events(self) -> list[tuple[str, Dict[str, Any]]]:
        return list(self._emitted_events)


class IsolatedAddonRunner:
    def __init__(self, verifier: CapabilityVerifier) -> None:
        self._verifier = verifier

    def run(
        self,
        addon_id: str,
        kernel_id: str,
        granted_capabilities: frozenset[KernelCapability],
        handler: Callable[[AddonExecutionContext, Dict[str, Any]], Any],
        payload: Dict[str, Any] | None = None,
        initial_state: Dict[str, Any] | None = None,
    ) -> tuple[Any, AddonExecutionContext]:
        isolated_ctx = AddonExecutionContext(
            addon_id=addon_id,
            kernel_id=kernel_id,
            granted_capabilities=granted_capabilities,
            verifier=self._verifier,
            _scoped_state=dict(initial_state or {}),
        )
        result = handler(isolated_ctx, dict(payload or {}))
        return result, isolated_ctx
