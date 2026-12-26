"""Advanced isolated addon registry and kernel permission guard."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any

from .base import IsolationError
from .behavior_monitor import AgentBehaviorMonitor
from .pipes import AgentPipeManager


def _normalize_kernel(kernel: Any) -> str:
    value = getattr(kernel, "value", kernel)
    norm = str(value).strip()
    if not norm:
        raise IsolationError("Kernel identifier must be a non-empty string.")
    return norm


@dataclass
class IsolatedAddonSpec:
    """تعريف إضافة معزولة ومقيدة بأنوية وصلاحيات محددة."""

    addon_id: str
    allowed_kernels: frozenset[str]
    handler: Callable[[dict[str, Any]], Any]
    permissions: frozenset[str] = field(default_factory=frozenset)
    enabled: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)


class AddonIsolationRegistry:
    """سجل متقدم لإدارة الإضافات وفرض عزل الأنوية والحجر السلوكي."""

    def __init__(
        self,
        *,
        pipe_manager: AgentPipeManager | None = None,
        behavior_monitor: AgentBehaviorMonitor | None = None,
    ) -> None:
        self.pipe_manager = pipe_manager
        self.behavior_monitor = behavior_monitor
        self._addons: dict[str, IsolatedAddonSpec] = {}
        self._revoked: set[str] = set()

    def register_addon(
        self,
        addon_id: str,
        *,
        allowed_kernels: Iterable[Any],
        handler: Callable[[dict[str, Any]], Any],
        permissions: Iterable[str] = (),
        metadata: dict[str, Any] | None = None,
    ) -> IsolatedAddonSpec:
        aid = (addon_id or "").strip()
        if not aid:
            raise ValueError("addon_id must be a non-empty string")

        normalized_kernels = frozenset(_normalize_kernel(k) for k in allowed_kernels)
        if not normalized_kernels:
            raise IsolationError(f"Addon '{aid}' must declare at least one allowed kernel.")

        self._revoked.discard(aid)
        spec = IsolatedAddonSpec(
            addon_id=aid,
            allowed_kernels=normalized_kernels,
            handler=handler,
            permissions=frozenset(str(p).strip() for p in permissions if str(p).strip()),
            enabled=True,
            metadata=dict(metadata or {}),
        )
        self._addons[aid] = spec
        return spec

    def revoke_addon(self, addon_id: str) -> None:
        aid = addon_id.strip()
        self._addons.pop(aid, None)
        self._revoked.add(aid)

    def _check_access(
        self,
        addon_id: str,
        kernel: Any,
        *,
        required_permissions: Iterable[str] = (),
    ) -> tuple[IsolatedAddonSpec, str]:
        aid = (addon_id or "").strip()
        if not aid or aid in self._revoked:
            raise IsolationError(f"Addon '{aid}' is revoked or unregistered.")

        spec = self._addons.get(aid)
        if spec is None or not spec.enabled:
            raise IsolationError(f"Addon '{aid}' is not active in registry.")

        norm_kernel = _normalize_kernel(kernel)
        if norm_kernel not in spec.allowed_kernels:
            raise IsolationError(
                f"Kernel '{norm_kernel}' is outside allowed_kernels for addon '{aid}'."
            )

        if self.pipe_manager is not None:
            pipe_addons = getattr(self.pipe_manager, "_addons", None)
            if isinstance(pipe_addons, dict) and aid in pipe_addons:
                pipe_kernels = getattr(pipe_addons[aid], "allowed_kernels", None)
                if pipe_kernels is not None and norm_kernel not in pipe_kernels:
                    raise IsolationError(
                        f"Kernel '{norm_kernel}' is blocked by AgentPipeManager for addon '{aid}'."
                    )

        if self.behavior_monitor is not None and self.behavior_monitor.is_quarantined(aid):
            raise IsolationError(f"Addon '{aid}' is currently quarantined.")

        needed = {str(p).strip() for p in required_permissions if str(p).strip()}
        if needed and not needed.issubset(spec.permissions):
            missing = sorted(needed - spec.permissions)
            raise IsolationError(
                f"Addon '{aid}' lacks required permissions {missing}."
            )

        return spec, norm_kernel

    def invoke(
        self,
        addon_id: str,
        kernel: Any,
        payload: dict[str, Any] | None = None,
        *,
        required_permissions: Iterable[str] = (),
    ) -> Any:
        spec, _norm_kernel = self._check_access(
            addon_id,
            kernel,
            required_permissions=required_permissions,
        )
        return spec.handler(dict(payload or {}))
