"""AZMYPipeline — end-to-end coordinator over capabilities, learning, and orchestrator."""

from __future__ import annotations

import inspect
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from azmy.bridge.capabilities import detect_capabilities
from azmy.learning import LearningAdapter
from azmy.orchestrator.orchestrator import Orchestrator

_ADAPTER_ERRORS = (
    AttributeError,
    KeyError,
    OSError,
    RuntimeError,
    TypeError,
    ValueError,
)


@dataclass(frozen=True)
class PipelineRequest:
    """Input payload for a single pipeline execution."""

    task: str
    sequence: Sequence[str] = ()
    context: dict[str, Any] = field(default_factory=dict)
    run_learning: bool = True


@dataclass(frozen=True)
class PipelineResult:
    """Structured result of running AZMYPipeline."""

    ok: bool
    capabilities: dict[str, Any]
    learning_status: dict[str, Any]
    patterns: list[Any]
    orchestrator_result: Any
    warnings: tuple[str, ...] = ()
    refined: Any = None
    metadata: dict[str, Any] = field(default_factory=dict)


PipelineRunResult = PipelineResult


class AZMYPipeline:
    """Coordinates capability inspection, optional learning analysis, and orchestration."""

    def __init__(
        self,
        *,
        capabilities_fn: Callable[[], dict[str, Any]] = detect_capabilities,
        learning_adapter: LearningAdapter | None = None,
        orchestrator: Orchestrator | None = None,
        workflow_adapter: Any = None,
        kernels_adapter: Any = None,
    ) -> None:
        self._capabilities_fn = capabilities_fn
        self._learning = (
            learning_adapter if learning_adapter is not None else LearningAdapter()
        )
        self._orchestrator = (
            orchestrator if orchestrator is not None else Orchestrator()
        )
        self._workflow_adapter = workflow_adapter
        self._kernels_adapter = kernels_adapter

    def inspect_capabilities(self) -> dict[str, Any]:
        """Return current capability snapshot from the bridge layer."""
        return self._capabilities_fn()

    def run(
        self,
        request: PipelineRequest | str,
        *,
        source: str = "",
    ) -> PipelineResult:
        """Execute capabilities -> learning (optional) -> orchestrator -> workflow refine."""
        if isinstance(request, PipelineRequest):
            req = request
        else:
            ctx = {"source": source} if source else {}
            req = PipelineRequest(task=str(request), context=ctx)

        warnings: list[str] = []

        caps = self._collect_capabilities(warnings)
        learning_status, patterns = self._collect_learning(req, warnings)
        orchestrator_result, orch_ok = self._run_orchestrator(req, warnings)
        refined = self._run_workflow_refine(req, warnings)

        kernel_meta = self._run_kernels_audit(req, warnings)
        metadata: dict[str, Any] = dict(req.context)
        if kernel_meta:
            metadata.update(kernel_meta)
        metadata.setdefault("findings_count", 0)
        refined_ok = getattr(refined, "ok", None)
        final_ok = orch_ok or (refined_ok is True and not warnings)
        return PipelineResult(
            ok=final_ok,
            capabilities=caps,
            learning_status=learning_status,
            patterns=patterns,
            orchestrator_result=orchestrator_result,
            warnings=tuple(warnings),
            refined=refined,
            metadata=metadata,
        )

    def _collect_capabilities(self, warnings: list[str]) -> dict[str, Any]:
        try:
            raw = self._capabilities_fn()
            return raw if isinstance(raw, dict) else {"raw": raw}
        except (ImportError, *_ADAPTER_ERRORS) as exc:
            warnings.append(f"capabilities_unavailable: {type(exc).__name__}: {exc}")
            return {"available": False}

    def _collect_learning(
        self,
        request: PipelineRequest,
        warnings: list[str],
    ) -> tuple[dict[str, Any], list[Any]]:
        if not request.run_learning:
            return {"available": False, "mode": "skipped"}, []

        status_payload: dict[str, Any] = {"available": False, "mode": "unknown"}
        try:
            status_obj = self._learning.status()
            status_payload = {
                "available": bool(getattr(status_obj, "available", False)),
                "mode": str(getattr(status_obj, "mode", "fallback")),
                "reason": getattr(status_obj, "reason", None),
            }
        except (ImportError, *_ADAPTER_ERRORS) as exc:
            warnings.append(f"learning_status_error: {type(exc).__name__}: {exc}")
            return status_payload, []

        if not request.sequence:
            return status_payload, []

        try:
            response = self._learning.analyze(list(request.sequence))
            if not getattr(response, "ok", False):
                err = getattr(response, "error", None)
                if err:
                    warnings.append(f"learning_analyze_warning: {err}")
                return status_payload, []
            return status_payload, list(getattr(response, "patterns", []))
        except (ImportError, *_ADAPTER_ERRORS) as exc:
            warnings.append(f"learning_analyze_error: {type(exc).__name__}: {exc}")
            return status_payload, []

    def _run_workflow_refine(
        self,
        request: PipelineRequest,
        warnings: list[str],
    ) -> Any:
        adapter = self._workflow_adapter
        if adapter is None:
            return None
        source = request.context.get("source", "")
        try:
            for method_name in (
                "refine",
                "refine_code",
                "transform",
                "apply",
                "adapt",
                "run",
                "process",
                "execute",
            ):
                fn = getattr(adapter, method_name, None)
                if not callable(fn):
                    continue
                sig = inspect.signature(fn)
                params = sig.parameters
                if "source" in params:
                    return fn(request.task, source=source)
                if len(params) >= 2:
                    return fn(request.task, source)
                return fn(request.task)
            refiner = getattr(adapter, "refiner", None)
            if refiner is not None and callable(getattr(refiner, "refine", None)):
                return refiner.refine(request.task)
        except (ImportError, *_ADAPTER_ERRORS) as exc:
            warnings.append(f"workflow_refine_error: {type(exc).__name__}: {exc}")
        return None

    def _run_kernels_audit(
        self,
        request: PipelineRequest,
        warnings: list[str],
    ) -> dict[str, Any]:
        adapter = self._kernels_adapter
        if adapter is None:
            return {}
        try:
            for name in ("audit", "run", "process", "execute", "analyze"):
                fn = getattr(adapter, name, None)
                if not callable(fn):
                    continue
                sig = inspect.signature(fn)
                params = sig.parameters
                if "source" in params:
                    out = fn(request.task, source=request.context.get("source", ""))
                elif len(params) >= 2:
                    out = fn(request.task, request.context.get("source", ""))
                else:
                    out = fn(request.task)
                if isinstance(out, dict):
                    return out
                if hasattr(out, "__dict__"):
                    return dict(vars(out))
                return {"result": out}
        except (ImportError, *_ADAPTER_ERRORS) as exc:
            warnings.append(f"kernels_audit_error: {type(exc).__name__}: {exc}")
        return {}

    def _run_orchestrator(
        self,
        request: PipelineRequest,
        warnings: list[str],
    ) -> tuple[Any, bool]:
        try:
            result = self._orchestrator.process(request.task)
            ok = True
            if isinstance(result, dict) and "success" in result:
                ok = bool(result["success"])
            elif hasattr(result, "success"):
                ok = bool(result.success)
            return result, ok
        except _ADAPTER_ERRORS as exc:
            warnings.append(f"orchestrator_error: {type(exc).__name__}: {exc}")
            return None, False
