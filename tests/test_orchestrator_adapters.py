from __future__ import annotations

from azmy.orchestrator import Orchestrator


class _FakeWorkflow:
    def scan_secrets(self, code: str, source: str = "<mem>"):
        return {"ok": True, "source": source, "findings": []}

    def refine_code(self, code: str, language: str = "python"):
        return {"ok": True, "language": language, "code": code.strip()}


class _FakeKernels:
    def audit_status(self):
        return {"ok": True, "kernel": "audit"}

    def brain_status(self):
        return {"ok": True, "kernel": "brain"}


def test_orchestrator_optional_adapters_injected() -> None:
    orch = Orchestrator(
        workflow_adapter=_FakeWorkflow(),
        kernels_adapter=_FakeKernels(),
    )
    wf_res = orch.inspect_code_workflow("x = 1", source="demo.py")
    assert wf_res is not None
    assert wf_res["scan"]["ok"] is True
    assert wf_res["refined"]["code"] == "x = 1"

    k_res = orch.check_kernels_status()
    assert k_res is not None
    assert k_res["audit"]["ok"] is True
    assert k_res["brain"]["ok"] is True


def test_orchestrator_adapters_graceful_fallback(monkeypatch) -> None:
    orch = Orchestrator()
    monkeypatch.setattr(orch, "_resolve_workflow_adapter", lambda: None)
    monkeypatch.setattr(orch, "_resolve_kernels_adapter", lambda: None)

    assert orch.inspect_code_workflow("x = 1") is None
    assert orch.check_kernels_status() is None
