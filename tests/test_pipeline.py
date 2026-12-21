from __future__ import annotations

from azmy.kernels import BackboneKernelsAdapter
from azmy.orchestrator import AZMYPipeline, PipelineRunResult
from azmy.workflow import BackboneWorkflowAdapter


class _Detector:
    def detect(self, payload: object) -> list[dict[str, object]]:
        return []

    def get_report(self) -> dict[str, object]:
        return {"total": 0}


class _Refiner:
    def refine(self, code: str) -> str:
        return code.strip() + "\n"


class _Audit:
    def status(self) -> dict[str, object]:
        return {"running": True}

    def inspect_text(self, text: str) -> dict[str, object]:
        return {"clean": True}


class _Brain:
    def status(self) -> dict[str, object]:
        return {"ready": True}


def test_azmy_pipeline_unit() -> None:
    pipeline = AZMYPipeline(
        workflow_adapter=BackboneWorkflowAdapter(
            detector=_Detector(), refiner=_Refiner()
        ),
        kernels_adapter=BackboneKernelsAdapter(
            audit_kernel=_Audit(), brain_kernel=_Brain()
        ),
    )
    result = pipeline.run("  x = 1  ", source="sample.py")
    assert isinstance(result, PipelineRunResult)
    assert result.ok is True
    assert result.refined.refined_code == "x = 1\n"
    assert result.metadata["findings_count"] == 0
