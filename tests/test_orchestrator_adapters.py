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


def test_orchestrator_process_inspect_workflow_flag(monkeypatch, tmp_path) -> None:
    import sys
    import types

    generated_file = tmp_path / "gen.py"
    generated_file.write_text("x = 1\n", encoding="utf-8")

    class _DummyPlugin:
        def compile(self, contract, output_dir):
            return [str(generated_file)]

    fake_mod = types.ModuleType("azmy.backbone_real.compilers")
    fake_mod.REGISTRY = {"langgraph": _DummyPlugin()}
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.compilers", fake_mod)

    orch = Orchestrator(workflow_adapter=_FakeWorkflow())
    monkeypatch.setattr(
        orch,
        "_validate_generated_code",
        lambda files: {"ast_valid": True, "errors": []},
    )

    res_off = orch.process("build graph", output_dir=str(tmp_path))
    assert "workflow_inspection" not in (res_off.validation_report or {})

    res_on = orch.process(
        "build graph",
        output_dir=str(tmp_path),
        inspect_workflow=True,
        workflow_source="graph.py",
        workflow_language="python",
    )
    wf = (res_on.validation_report or {}).get("workflow_inspection")
    assert wf is not None
    assert wf["scan"]["source"] == "graph.py"
    assert wf["refined"]["language"] == "python"


class _FakeWorkflowWithSecrets:
    def scan_secrets(self, code: str, source: str = "<mem>"):
        return {
            "ok": True,
            "source": source,
            "findings": [{"type": "generic_token", "line": 1}],
        }

    def refine_code(self, code: str, language: str = "python"):
        return {"ok": True, "language": language, "code": code.strip()}


def test_orchestrator_process_fail_on_workflow_secrets(monkeypatch, tmp_path) -> None:
    import sys
    import types

    generated_file = tmp_path / "gen.py"
    generated_file.write_text("x = 1\n", encoding="utf-8")

    class _DummyPlugin:
        def compile(self, contract, output_dir):
            return [str(generated_file)]

    fake_mod = types.ModuleType("azmy.backbone_real.compilers")
    fake_mod.REGISTRY = {"langgraph": _DummyPlugin()}
    monkeypatch.setitem(sys.modules, "azmy.backbone_real.compilers", fake_mod)

    orch = Orchestrator(workflow_adapter=_FakeWorkflowWithSecrets())
    monkeypatch.setattr(
        orch,
        "_validate_generated_code",
        lambda files: {"ast_valid": True, "errors": []},
    )

    res_default = orch.process(
        "token = 'abc'",
        output_dir=str(tmp_path),
        inspect_workflow=True,
    )
    assert res_default.validation_passed is True

    res_strict = orch.process(
        "token = 'abc'",
        output_dir=str(tmp_path),
        inspect_workflow=True,
        fail_on_workflow_secrets=True,
    )
    assert res_strict.validation_passed is False
    assert res_strict.validation_report["workflow_inspection"]["scan"]["findings"]


class _FakeArabicKernels:
    def __init__(self) -> None:
        self._kernels = {
            "brain": {"status": "ready", "kernel": "Brain", "lang": "ar"},
            "vision": {"status": "ready", "kernel": "Vision", "lang": "ar"},
            "code": {"status": "ready", "kernel": "Code", "lang": "ar"},
            "audit": {"status": "ready", "kernel": "Audit", "lang": "ar"},
            "domain": {"status": "ready", "kernel": "Domain", "lang": "ar"},
        }

    def brain_status(self) -> dict:
        return self._kernels["brain"]

    def vision_status(self) -> dict:
        return self._kernels["vision"]

    def code_status(self) -> dict:
        return self._kernels["code"]

    def audit_status(self) -> dict:
        return self._kernels["audit"]

    def domain_status(self) -> dict:
        return self._kernels["domain"]

    def kernels_status(self) -> dict:
        return dict(self._kernels)


def test_orchestrator_arabic_kernels_status() -> None:
    kernels = _FakeArabicKernels()
    orch = Orchestrator(kernels_adapter=kernels)

    status = orch.check_kernels_status()
    expected_keys = ("brain", "vision", "code", "audit", "domain")

    for key in expected_keys:
        assert key in status
        assert status[key]["status"] == "ready"
        assert status[key]["lang"] == "ar"

    assert kernels.brain_status()["kernel"] == "Brain"
    assert kernels.vision_status()["kernel"] == "Vision"
    assert kernels.code_status()["kernel"] == "Code"
    assert kernels.audit_status()["kernel"] == "Audit"
    assert kernels.domain_status()["kernel"] == "Domain"
