from __future__ import annotations

import importlib
import sys
from dataclasses import dataclass
from typing import Any


class WorkflowEngineUnavailableError(RuntimeError):
    pass


@dataclass
class WorkflowEngineAdapter:
    available: bool
    _engine: Any = None

    def run(
        self, workflow_name: str, payload: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        if not self.available or self._engine is None:
            return {"ok": False, "error": "workflow_engine unavailable"}
        data = {} if payload is None else dict(payload)
        return dict(self._engine.run(workflow_name, data))


def load_workflow_engine_adapter(allow_fallback: bool = True) -> WorkflowEngineAdapter:
    try:
        mod = sys.modules.get("azmy.backbone_real.workflow_engine")
        if mod is None:
            mod = importlib.import_module("azmy.backbone_real.workflow_engine")
    except Exception as exc:
        if allow_fallback:
            return WorkflowEngineAdapter(available=False, _engine=None)
        raise WorkflowEngineUnavailableError(
            "azmy.backbone_real.workflow_engine unavailable"
        ) from exc
    engine_cls = getattr(mod, "WorkflowEngine", None)
    if engine_cls is None:
        if allow_fallback:
            return WorkflowEngineAdapter(available=False, _engine=None)
        raise WorkflowEngineUnavailableError("WorkflowEngine missing")
    return WorkflowEngineAdapter(available=True, _engine=engine_cls())


__all__ = [
    "WorkflowEngineAdapter",
    "WorkflowEngineUnavailableError",
    "load_workflow_engine_adapter",
]
