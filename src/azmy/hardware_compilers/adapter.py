"""HardwareCompilersAdapter — lazy, isolation-safe wrapper over hardware_compilers."""

from __future__ import annotations

import importlib
from typing import Any

from azmy.adapters._errors import AdapterUnavailableError

from .contracts import (
    SUPPORTED_HARDWARE_COMPILERS,
    HardwareCompilerRequest,
    HardwareCompilerResult,
)


class HardwareCompilersAdapter:
    """Lazy wrapper over backbone_agents.hardware_compilers modules."""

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
            self._pkg = importlib.import_module("backbone_agents.hardware_compilers")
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
                    f"backbone_agents.hardware_compilers unavailable (strict mode): {self._load_error}"
                ) from exc

    def list_supported(self) -> list[str]:
        """Return supported hardware compiler module names."""
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked and not self._allow_fallback:
            raise AdapterUnavailableError(
                self._load_error or "hardware_compilers backbone not linked"
            )
        return list(SUPPORTED_HARDWARE_COMPILERS)

    def resolve_module(self, name: str) -> Any:
        """Lazily import a hardware compiler module from backbone_agents."""
        if name not in SUPPORTED_HARDWARE_COMPILERS:
            raise ValueError(f"Unsupported hardware compiler: {name}")
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked or self._pkg is None:
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    self._load_error or "hardware_compilers backbone not linked"
                )
            return None
        try:
            return importlib.import_module(f"backbone_agents.hardware_compilers.{name}")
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
                    f"Hardware compiler '{name}' unavailable (strict mode): {err}"
                ) from exc
            return None

    def run_compiler(self, request: HardwareCompilerRequest) -> HardwareCompilerResult:
        """Execute a resolved hardware compiler module if it exposes compile/analyze."""
        mod = self.resolve_module(request.compiler_name)
        if mod is None:
            return HardwareCompilerResult(
                ok=False,
                compiler_name=request.compiler_name,
                error=self._load_error
                or f"hardware compiler '{request.compiler_name}' not available",
            )
        try:
            for attr in ("compile", "analyze", "run"):
                fn = getattr(mod, attr, None)
                if callable(fn):
                    return HardwareCompilerResult(
                        ok=True,
                        compiler_name=request.compiler_name,
                        output=fn(request.payload, **request.options),
                    )
            return HardwareCompilerResult(
                ok=False,
                compiler_name=request.compiler_name,
                error="resolved module exposes no callable entrypoint",
            )
        except (RuntimeError, ValueError, TypeError, AttributeError, OSError) as exc:
            err = f"{type(exc).__name__}: {exc}"
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    f"Hardware compilation failed for '{request.compiler_name}': {err}"
                ) from exc
            return HardwareCompilerResult(
                ok=False,
                compiler_name=request.compiler_name,
                error=err,
            )
