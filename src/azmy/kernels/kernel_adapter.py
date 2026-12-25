from __future__ import annotations

import importlib
from typing import Any

from .contracts import KernelExecutionView, KernelStatusView


def _load_kernel_symbol(attr: str) -> Any:
    last_error: Exception | None = None
    for mod_name in (
        "azmy.backbone_real.kernels",
        "backbone_agents.kernels",
    ):
        try:
            mod = importlib.import_module(mod_name)
            return getattr(mod, attr)
        except (ImportError, ModuleNotFoundError, AttributeError) as exc:
            last_error = exc
    raise ImportError(f"Unable to load kernel symbol {attr}: {last_error}")


class BackboneKernelsAdapter:
    """Thin adapter over backbone_agents.kernels (AuditKernel, BrainKernel)."""

    def __init__(
        self,
        audit_kernel: Any | None = None,
        brain_kernel: Any | None = None,
    ) -> None:
        if audit_kernel is None:
            audit_cls = _load_kernel_symbol("AuditKernel")
            audit_kernel = audit_cls(auto_start=False)
        if brain_kernel is None:
            brain_cls = _load_kernel_symbol("BrainKernel")
            brain_kernel = brain_cls()

        self._audit = audit_kernel
        self._brain = brain_kernel

    def audit_status(self) -> KernelStatusView:
        try:
            raw = self._audit.status()
            state = raw if isinstance(raw, dict) else {"value": raw}
            return KernelStatusView(ok=True, kernel_name="AuditKernel", state=state)
        except (RuntimeError, ValueError, TypeError, AttributeError) as exc:
            return KernelStatusView(
                ok=False, kernel_name="AuditKernel", state={}, error=str(exc)
            )

    def brain_status(self) -> KernelStatusView:
        try:
            raw = self._brain.status()
            state = raw if isinstance(raw, dict) else {"value": raw}
            return KernelStatusView(ok=True, kernel_name="BrainKernel", state=state)
        except (RuntimeError, ValueError, TypeError, AttributeError) as exc:
            return KernelStatusView(
                ok=False, kernel_name="BrainKernel", state={}, error=str(exc)
            )

    def inspect_text(self, text: str) -> KernelExecutionView:
        try:
            result = self._audit.inspect_text(text)
            return KernelExecutionView(ok=True, output=result)
        except (RuntimeError, ValueError, TypeError, AttributeError) as exc:
            return KernelExecutionView(ok=False, error=str(exc))
