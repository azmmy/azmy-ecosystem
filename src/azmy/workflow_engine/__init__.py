from __future__ import annotations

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
    from azmy._lazy_adapter import load_backbone_symbol

    try:
        engine = load_backbone_symbol(
            "azmy.backbone_real.workflow_engine",
            "WorkflowEngine",
            error_cls=WorkflowEngineUnavailableError,
        )
    except WorkflowEngineUnavailableError:
        if allow_fallback:
            return WorkflowEngineAdapter(available=False, _engine=None)
        raise
    return WorkflowEngineAdapter(available=True, _engine=engine)


__all__ = [
    "WorkflowEngineAdapter",
    "WorkflowEngineUnavailableError",
    "load_workflow_engine_adapter",
]
