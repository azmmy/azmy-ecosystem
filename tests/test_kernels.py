from __future__ import annotations

import importlib

import pytest

from azmy.kernels import (
    BackboneKernelsAdapter,
    KernelExecutionView,
    KernelStatusView,
)


class _StubAuditKernel:
    def status(self) -> dict[str, object]:
        return {"running": True, "events": 0}

    def inspect_text(self, text: str) -> dict[str, object]:
        return {"clean": "secret" not in text.lower()}


class _StubBrainKernel:
    def status(self) -> dict[str, object]:
        return {"ready": True}


def test_kernels_status_and_inspect_unit() -> None:
    adapter = BackboneKernelsAdapter(
        audit_kernel=_StubAuditKernel(),
        brain_kernel=_StubBrainKernel(),
    )
    audit = adapter.audit_status()
    brain = adapter.brain_status()
    inspected = adapter.inspect_text("hello world")

    assert isinstance(audit, KernelStatusView) and audit.ok is True
    assert isinstance(brain, KernelStatusView) and brain.ok is True
    assert isinstance(inspected, KernelExecutionView) and inspected.ok is True
    assert inspected.output == {"clean": True}


def test_kernels_missing_backbone_raises(monkeypatch) -> None:
    def fail_import(name: str):
        raise ModuleNotFoundError(name)

    monkeypatch.setattr(importlib, "import_module", fail_import)
    with pytest.raises(ImportError):
        BackboneKernelsAdapter()


def test_kernels_integration_backbone_real() -> None:
    pytest.importorskip("azmy.backbone_real.kernels")
    adapter = BackboneKernelsAdapter()
    assert adapter.audit_status().ok is True
    assert adapter.brain_status().ok is True


def test_load_kernel_symbol_handles_import_error_gracefully(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify that ImportError during kernel module load is captured and re-raised."""

    def mock_import_module(name: str):
        raise ImportError(f"No module named '{name}'")

    monkeypatch.setattr("importlib.import_module", mock_import_module)

    from azmy.kernels.kernel_adapter import _load_kernel_symbol

    with pytest.raises(ImportError, match="Unable to load kernel symbol TestKernel"):
        _load_kernel_symbol("TestKernel")
