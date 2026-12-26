"""CompilersAdapter — lazy, isolation-safe wrapper over backbone_agents.compilers."""

from __future__ import annotations

import importlib
from typing import Any

from azmy.adapters._errors import AdapterUnavailableError

from .contracts import (
    SUPPORTED_COMPILERS,
    SUPPORTED_FRAMEWORK_ADAPTERS,
    CompilerRequest,
    CompilerResult,
)


class CompilersAdapter:
    """Lazy wrapper over backbone_agents.compilers registry and helpers."""

    backbone_linked: bool = False
    _loaded: bool = False
    _load_error: str | None = None

    def __init__(self, allow_fallback: bool = True) -> None:
        self._allow_fallback = allow_fallback
        self._compilers_pkg: Any = None

    def _lazy_load(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        try:
            from backbone_agents import compilers as compilers_pkg

            self._compilers_pkg = compilers_pkg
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
                    f"backbone_agents.compilers unavailable (strict mode): {self._load_error}"
                ) from exc

    def list_registered(self) -> list[str]:
        """Return registered compiler names from backbone or fallback tuple."""
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked or self._compilers_pkg is None:
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    self._load_error or "compilers backbone not linked"
                )
            return list(SUPPORTED_COMPILERS)
        registry = getattr(self._compilers_pkg, "REGISTRY", {})
        if isinstance(registry, dict) and registry:
            return sorted(str(k) for k in registry)
        return list(SUPPORTED_COMPILERS)

    def get_compiler(self, name: str) -> Any:
        """Resolve a compiler by name from backbone_agents.compilers.get."""
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked or self._compilers_pkg is None:
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    self._load_error or "compilers backbone not linked"
                )
            return None
        try:
            return self._compilers_pkg.get(name)
        except (
            KeyError,
            LookupError,
            AttributeError,
            RuntimeError,
            TypeError,
            ValueError,
        ) as exc:
            err = f"{type(exc).__name__}: {exc}"
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    f"Compiler '{name}' unavailable (strict mode): {err}"
                ) from exc
            return None

    def compile_spec(self, request: CompilerRequest) -> CompilerResult:
        """Compile a workflow spec using the requested compiler name."""
        compiler = self.get_compiler(request.compiler_name)
        if compiler is None:
            return CompilerResult(
                ok=False,
                compiler_name=request.compiler_name,
                error=self._load_error
                or f"compiler '{request.compiler_name}' not available",
            )
        try:
            if hasattr(compiler, "compile"):
                output = compiler.compile(request.spec, **request.options)
            elif callable(compiler):
                output = compiler(request.spec, **request.options)
            else:
                return CompilerResult(
                    ok=False,
                    compiler_name=request.compiler_name,
                    error="resolved compiler is not callable and has no compile() method",
                )
            return CompilerResult(
                ok=True,
                compiler_name=request.compiler_name,
                output=output,
            )
        except (RuntimeError, ValueError, TypeError, AttributeError, OSError) as exc:
            err = f"{type(exc).__name__}: {exc}"
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    f"Compilation failed for '{request.compiler_name}': {err}"
                ) from exc
            return CompilerResult(
                ok=False,
                compiler_name=request.compiler_name,
                error=err,
            )

    def list_framework_adapters(self) -> list[str]:
        """Return supported framework adapter module names."""
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked and not self._allow_fallback:
            raise AdapterUnavailableError(
                self._load_error or "framework_adapters backbone not linked"
            )
        return list(SUPPORTED_FRAMEWORK_ADAPTERS)

    def resolve_framework_adapter(self, name: str) -> Any:
        """Lazily import a framework adapter module from backbone_agents.framework_adapters."""
        if name not in SUPPORTED_FRAMEWORK_ADAPTERS:
            raise ValueError(f"Unsupported framework adapter: {name}")
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked or self._compilers_pkg is None:
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    self._load_error or "framework_adapters backbone not linked"
                )
            return None
        try:
            return importlib.import_module(f"backbone_agents.framework_adapters.{name}")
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
                    f"Framework adapter '{name}' unavailable (strict mode): {err}"
                ) from exc
            return None
