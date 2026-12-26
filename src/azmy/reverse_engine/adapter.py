"""ReverseEngineAdapter — lazy, isolation-safe wrapper over reverse_engine."""

from __future__ import annotations

import importlib
from typing import Any

from azmy.adapters._errors import AdapterUnavailableError

from .contracts import (
    SUPPORTED_REVERSE_ENGINE_MODULES,
    ReverseEngineRequest,
    ReverseEngineResult,
)


class ReverseEngineAdapter:
    """Lazy wrapper over backbone_agents.reverse_engine modules."""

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
            self._pkg = importlib.import_module("backbone_agents.reverse_engine")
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
                    f"backbone_agents.reverse_engine unavailable (strict mode): {self._load_error}"
                ) from exc

    def list_supported(self) -> list[str]:
        """Return supported reverse engine module names."""
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked and not self._allow_fallback:
            raise AdapterUnavailableError(
                self._load_error or "reverse_engine backbone not linked"
            )
        return list(SUPPORTED_REVERSE_ENGINE_MODULES)

    def resolve_module(self, name: str) -> Any:
        """Lazily import a reverse engine module from backbone_agents."""
        if name not in SUPPORTED_REVERSE_ENGINE_MODULES:
            raise ValueError(f"Unsupported reverse engine module: {name}")
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked or self._pkg is None:
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    self._load_error or "reverse_engine backbone not linked"
                )
            return None
        try:
            return importlib.import_module(f"backbone_agents.reverse_engine.{name}")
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
                    f"Reverse engine module '{name}' unavailable (strict mode): {err}"
                ) from exc
            return None

    def run_module(self, request: ReverseEngineRequest) -> ReverseEngineResult:
        """Execute a resolved reverse engine module if it exposes analyze/extract/run."""
        mod = self.resolve_module(request.module_name)
        if mod is None:
            return ReverseEngineResult(
                ok=False,
                module_name=request.module_name,
                error=self._load_error
                or f"reverse engine module '{request.module_name}' not available",
            )
        try:
            for attr in ("analyze", "extract", "run"):
                fn = getattr(mod, attr, None)
                if callable(fn):
                    return ReverseEngineResult(
                        ok=True,
                        module_name=request.module_name,
                        output=fn(request.payload, **request.options),
                    )
            return ReverseEngineResult(
                ok=False,
                module_name=request.module_name,
                error="resolved module exposes no callable entrypoint",
            )
        except (RuntimeError, ValueError, TypeError, AttributeError, OSError) as exc:
            err = f"{type(exc).__name__}: {exc}"
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    f"Reverse engine failed for '{request.module_name}': {err}"
                ) from exc
            return ReverseEngineResult(
                ok=False,
                module_name=request.module_name,
                error=err,
            )
