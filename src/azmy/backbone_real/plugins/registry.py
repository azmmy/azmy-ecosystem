"""Addon registry with auto-quarantine and optional metrics recording.

The metrics hook is best-effort: lazy import + try/except so observability
never breaks execution or violates architectural isolation.
"""
from __future__ import annotations

import time as _time
from dataclasses import dataclass
from typing import Any, Callable, Dict, Set

from .capabilities import (
    CapabilityVerifier,
    CapabilityViolationError,
    KernelCapability,
)
from .isolation import AddonExecutionContext, IsolatedAddonRunner

AddonHandler = Callable[[AddonExecutionContext, Dict[str, Any]], Any]


# ═══════════════════════════════════════════════════════════════
# Lazy metrics hook — best-effort, never breaks execution.
# ═══════════════════════════════════════════════════════════════

def _record_metric(kernel_id: str, addon_id: str, status: str,
                   duration_ms: float, error: str = None) -> None:
    try:
        from backbone_agents.observability.metrics import get_metrics_collector
        mc = get_metrics_collector()
        agent = f"{kernel_id}:{addon_id}"
        if status == "completed":
            mc.record_success(agent, duration_ms)
        else:
            mc.record_failure(agent, error or status, duration_ms)
    except Exception:
        pass


@dataclass(frozen=True)
class AddonManifest:
    addon_id: str
    kernel_id: str
    requested_capabilities: frozenset[KernelCapability]
    version: str = "1.0.0"


@dataclass
class RegisteredAddon:
    manifest: AddonManifest
    handler: AddonHandler
    granted_capabilities: frozenset[KernelCapability]
    quarantined: bool = False
    quarantine_reason: str | None = None


class AddonRegistry:
    def __init__(self, verifier: CapabilityVerifier) -> None:
        self._verifier = verifier
        self._runner = IsolatedAddonRunner(verifier=verifier)
        self._addons: Dict[tuple[str, str], RegisteredAddon] = {}
        self._kernel_states: Dict[str, Dict[str, Any]] = {}
        self._quarantined_ids: Set[tuple[str, str]] = set()

    def set_kernel_state(self, kernel_id: str, state: Dict[str, Any]) -> None:
        self._kernel_states[kernel_id] = dict(state)

    def get_kernel_state(self, kernel_id: str) -> Dict[str, Any]:
        return dict(self._kernel_states.get(kernel_id, {}))

    def register(self, manifest: AddonManifest, handler: AddonHandler) -> RegisteredAddon:
        policy = self._verifier.get_policy(manifest.kernel_id)
        active_addons = sum(
            1 for (k_id, _), item in self._addons.items()
            if k_id == manifest.kernel_id and not item.quarantined
        )
        if active_addons >= policy.max_addons:
            raise RuntimeError(
                f"Kernel '{manifest.kernel_id}' reached max_addons limit ({policy.max_addons})"
            )

        granted = self._verifier.verify_grant(
            addon_id=manifest.addon_id,
            kernel_id=manifest.kernel_id,
            requested=manifest.requested_capabilities,
        )
        record = RegisteredAddon(
            manifest=manifest,
            handler=handler,
            granted_capabilities=granted,
        )
        self._addons[(manifest.kernel_id, manifest.addon_id)] = record
        return record

    def is_quarantined(self, kernel_id: str, addon_id: str) -> bool:
        return (kernel_id, addon_id) in self._quarantined_ids

    def execute(
        self,
        kernel_id: str,
        addon_id: str,
        payload: Dict[str, Any] | None = None,
    ) -> tuple[Any, AddonExecutionContext]:
        key = (kernel_id, addon_id)
        if key not in self._addons:
            raise KeyError(f"Addon '{addon_id}' is not registered on kernel '{kernel_id}'")

        addon = self._addons[key]
        if addon.quarantined:
            raise PermissionError(
                f"Addon '{addon_id}' is quarantined: {addon.quarantine_reason}"
            )

        _start = _time.time()
        import uuid as _uuid
        _task_id = _uuid.uuid4().hex[:8]
        try:
            from backbone_agents.observability.tracing import get_flow_tracer
            _ft = get_flow_tracer()
        except Exception:
            _ft = None

        def _do_run():
            return self._runner.run(
                addon_id=addon_id,
                kernel_id=kernel_id,
                granted_capabilities=addon.granted_capabilities,
                handler=addon.handler,
                payload=payload,
                initial_state=self.get_kernel_state(kernel_id),
            )

        try:
            if _ft is not None:
                with _ft.span(_task_id, f"{kernel_id}:{addon_id}", "execute"):
                    result, ctx = _do_run()
            else:
                result, ctx = _do_run()
            _record_metric(kernel_id, addon_id, "completed", (_time.time() - _start) * 1000)
            return result, ctx
        except CapabilityViolationError as e:
            addon.quarantined = True
            addon.quarantine_reason = str(e)
            self._quarantined_ids.add(key)
            _record_metric(kernel_id, addon_id, "quarantined",
                           (_time.time() - _start) * 1000, str(e))
            raise
        except Exception as e:
            _record_metric(kernel_id, addon_id, "failed",
                           (_time.time() - _start) * 1000, str(e))
            raise

