from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from azmy.kernels import BackboneKernelsAdapter, KernelStatusView
from azmy.workflow import BackboneWorkflowAdapter, RefineResult, WorkflowScanReport


@dataclass(frozen=True)
class PipelineRunResult:
    ok: bool
    scan: WorkflowScanReport
    refined: RefineResult
    audit_status: KernelStatusView
    brain_status: KernelStatusView
    metadata: dict[str, Any]


class AZMYPipeline:
    """Coordinates workflow inspection/refinement and kernel health checks."""

    def __init__(
        self,
        workflow_adapter: BackboneWorkflowAdapter | None = None,
        kernels_adapter: BackboneKernelsAdapter | None = None,
    ) -> None:
        self._workflow = workflow_adapter or BackboneWorkflowAdapter()
        self._kernels = kernels_adapter or BackboneKernelsAdapter()

    def run(
        self,
        code: str,
        source: str = "<pipeline>",
        language: str = "python",
    ) -> PipelineRunResult:
        scan = self._workflow.scan_secrets(code, source=source)
        refined = self._workflow.refine_code(code, language=language)
        audit = self._kernels.audit_status()
        brain = self._kernels.brain_status()

        ok = bool(scan.ok and refined.ok and audit.ok and brain.ok)
        return PipelineRunResult(
            ok=ok,
            scan=scan,
            refined=refined,
            audit_status=audit,
            brain_status=brain,
            metadata={
                "source": source,
                "language": language,
                "findings_count": len(scan.findings),
            },
        )
