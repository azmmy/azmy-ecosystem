from __future__ import annotations

import pytest

from azmy.workflow import BackboneWorkflowAdapter, RefineResult, WorkflowScanReport


class _StubDetector:
    def detect(
        self, content: object, source: str = "<memory>"
    ) -> list[dict[str, object]]:
        if isinstance(content, dict):
            text = "\n".join(
                str(node.get("code", ""))
                for node in content.get("nodes", [])
                if isinstance(node, dict)
            )
        else:
            text = str(content)
        if "TOKEN=" in text:
            return [
                {
                    "rule_id": "ENV_TOKEN",
                    "line_number": 1,
                    "severity": "high",
                    "summary": "token",
                }
            ]
        return []

    def get_report(self) -> dict[str, object]:
        return {"total": 1}


class _StubRefiner:
    def refine(self, code: str, language: str = "python") -> str:
        return code.strip() + "\n"


def test_workflow_scan_and_refine_unit() -> None:
    adapter = BackboneWorkflowAdapter(detector=_StubDetector(), refiner=_StubRefiner())
    report = adapter.scan_secrets("TOKEN=abc", source="app.env")
    assert isinstance(report, WorkflowScanReport)
    assert report.ok is True
    assert len(report.findings) == 1
    assert report.findings[0].rule_id == "ENV_TOKEN"
    assert report.raw_report == {"total": 1}

    refined = adapter.refine_code("  x = 1  ")
    assert isinstance(refined, RefineResult)
    assert refined.ok is True
    assert refined.refined_code == "x = 1\n"


def test_workflow_loader_missing_backbone_raises(monkeypatch) -> None:
    import importlib

    def fail_import(name: str):
        raise ModuleNotFoundError(name)

    monkeypatch.setattr(importlib, "import_module", fail_import)
    with pytest.raises(ImportError):
        BackboneWorkflowAdapter()


def test_workflow_integration_backbone_real() -> None:
    pytest.importorskip("azmy.backbone_real.workflow_engine.security")
    adapter = BackboneWorkflowAdapter()
    report = adapter.scan_secrets("safe = 42")
    assert report.ok is True
