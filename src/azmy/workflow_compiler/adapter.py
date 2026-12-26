"""WorkflowCompilerAdapter — lazy, isolation-safe wrapper over workflow_compiler."""

from __future__ import annotations

import importlib
from typing import Any

from azmy.adapters._errors import AdapterUnavailableError

from .contracts import (
    SUPPORTED_WORKFLOW_COMPILER_MODULES,
    WorkflowCompilerRequest,
    WorkflowCompilerResult,
)


class WorkflowCompilerAdapter:
    """Lazy wrapper over backbone_agents.workflow_compiler modules."""

    backbone_linked: bool = False
    _loaded: bool = False
    _load_error: str | None = None

    def __init__(self, allow_fallback: bool = True) -> None:
        self._allow_fallback = allow_fallback
        self._pkg: Any = None

    def _lazy_load(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        try:
            self._pkg = importlib.import_module("backbone_agents.workflow_compiler")
            self.backbone_linked = True
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            ValueError,
            TypeError,
            TimeoutError,
            OSError,
        ) as exc:
            self._load_error = f"{type(exc).__name__}: {exc}"
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    f"backbone_agents.workflow_compiler unavailable (strict mode): {self._load_error}"
                ) from exc

    def list_supported(self) -> list[str]:
        """Return supported workflow compiler module names."""
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked and not self._allow_fallback:
            raise AdapterUnavailableError(
                self._load_error or "workflow_compiler backbone not linked"
            )
        return list(SUPPORTED_WORKFLOW_COMPILER_MODULES)

    def resolve_module(self, name: str) -> Any:
        """Lazily import a workflow compiler module from backbone_agents."""
        if name not in SUPPORTED_WORKFLOW_COMPILER_MODULES:
            raise ValueError(f"Unsupported workflow compiler module: {name}")
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked or self._pkg is None:
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    self._load_error or "workflow_compiler backbone not linked"
                )
            return None
        try:
            return importlib.import_module(f"backbone_agents.workflow_compiler.{name}")
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            ValueError,
            TypeError,
            OSError,
        ) as exc:
            err = f"{type(exc).__name__}: {exc}"
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    f"Workflow compiler module '{name}' unavailable (strict mode): {err}"
                ) from exc
            return None

    def run_module(self, request: WorkflowCompilerRequest) -> WorkflowCompilerResult:
        """Execute a resolved workflow compiler module if it exposes compile/parse/run."""
        mod = self.resolve_module(request.module_name)
        if mod is None:
            return WorkflowCompilerResult(
                ok=False,
                module_name=request.module_name,
                error=self._load_error
                or f"workflow compiler module '{request.module_name}' not available",
            )
        try:
            for attr in ("compile", "parse", "run"):
                fn = getattr(mod, attr, None)
                if callable(fn):
                    return WorkflowCompilerResult(
                        ok=True,
                        module_name=request.module_name,
                        output=fn(request.payload, **request.options),
                    )
            return WorkflowCompilerResult(
                ok=False,
                module_name=request.module_name,
                error="resolved module exposes no callable entrypoint",
            )
        except (RuntimeError, ValueError, TypeError, AttributeError, OSError) as exc:
            err = f"{type(exc).__name__}: {exc}"
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    f"Workflow compilation failed for '{request.module_name}': {err}"
                ) from exc
            return WorkflowCompilerResult(
                ok=False,
                module_name=request.module_name,
                error=err,
            )
