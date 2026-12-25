from __future__ import annotations

import importlib
from typing import Any

from .contracts import RefineResult, SecretFindingView, WorkflowScanReport


def _load_backbone_symbol(module_candidates: tuple[str, ...], attr: str) -> Any:
    last_error: Exception | None = None
    for mod_name in module_candidates:
        try:
            mod = importlib.import_module(mod_name)
            return getattr(mod, attr)
        except (ImportError, ModuleNotFoundError, AttributeError) as exc:
            last_error = exc
    raise ImportError(
        f"Unable to load {attr} from backbone workflow_engine: {last_error}"
    )


class BackboneWorkflowAdapter:
    """Thin adapter over backbone workflow_engine security & refiner submodules."""

    def __init__(
        self,
        detector: Any | None = None,
        refiner: Any | None = None,
    ) -> None:
        if detector is None:
            detector_cls = _load_backbone_symbol(
                (
                    "azmy.backbone_real.workflow_engine.security",
                    "backbone_agents.workflow_engine.security",
                ),
                "SecretsDetector",
            )
            detector = detector_cls()
        if refiner is None:
            refiner_cls = _load_backbone_symbol(
                (
                    "azmy.backbone_real.workflow_engine.refiner",
                    "backbone_agents.workflow_engine.refiner",
                ),
                "CodeRefiner",
            )
            refiner = refiner_cls()

        self._detector = detector
        self._refiner = refiner

    def scan_secrets(
        self, content: str, source: str = "<memory>"
    ) -> WorkflowScanReport:
        payload: dict[str, Any] = (
            content
            if isinstance(content, dict)
            else {"nodes": [{"id": source, "code": content}]}
        )
        try:
            raw_findings = self._detector.detect(payload)
        except TypeError:
            try:
                raw_findings = self._detector.detect(content, source=source)
            except (ValueError, TypeError, RuntimeError, KeyError) as exc:
                return WorkflowScanReport(ok=False, findings=[], error=str(exc))
        except (ValueError, TypeError, RuntimeError, KeyError) as exc:
            return WorkflowScanReport(ok=False, findings=[], error=str(exc))

        if isinstance(raw_findings, (str, bytes, dict)):
            items: list[Any] = [raw_findings]
        elif isinstance(raw_findings, (list, tuple, set)):
            items = list(raw_findings)
        else:
            items = []

        findings: list[SecretFindingView] = []
        for item in items:
            if isinstance(item, dict):
                findings.append(
                    SecretFindingView(
                        rule_id=str(
                            item.get("rule_id") or item.get("rule") or "secret"
                        ),
                        line_number=int(
                            item.get("line_number") or item.get("line") or 0
                        ),
                        severity=str(item.get("severity") or "medium"),
                        summary=str(item.get("message") or item.get("summary") or ""),
                    )
                )
            else:
                findings.append(
                    SecretFindingView(
                        rule_id=str(getattr(item, "rule_id", "secret")),
                        line_number=int(getattr(item, "line_number", 0) or 0),
                        severity=str(getattr(item, "severity", "medium")),
                        summary=str(
                            getattr(item, "message", getattr(item, "summary", ""))
                        ),
                    )
                )

        raw_report: dict[str, Any] | None = None
        get_report = getattr(self._detector, "get_report", None)
        if callable(get_report):
            try:
                report_val = get_report()
                if isinstance(report_val, dict):
                    raw_report = report_val
            except (AttributeError, TypeError, RuntimeError):
                raw_report = None

        return WorkflowScanReport(
            ok=True,
            findings=findings,
            raw_report=raw_report,
            error=None,
        )

    def refine_code(self, code: str, language: str = "python") -> RefineResult:
        try:
            refined = self._refiner.refine(code, language=language)
        except TypeError:
            try:
                refined = self._refiner.refine(code)
            except (ValueError, TypeError, RuntimeError, KeyError) as exc:
                return RefineResult(ok=False, error=str(exc))
        except (ValueError, TypeError, RuntimeError, KeyError) as exc:
            return RefineResult(ok=False, error=str(exc))

        if isinstance(refined, dict):
            text = refined.get("code") or refined.get("refined_code")
            return RefineResult(
                ok=bool(refined.get("ok", text is not None)),
                refined_code=str(text) if text is not None else None,
                error=refined.get("error"),
            )
        return RefineResult(ok=True, refined_code=str(refined), error=None)
