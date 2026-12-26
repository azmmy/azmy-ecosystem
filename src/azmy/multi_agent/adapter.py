"""MultiAgentAdapter — lazy, isolation-safe wrapper over backbone_agents.multi_agent."""

from __future__ import annotations

import importlib
from typing import Any

from azmy.adapters._errors import AdapterUnavailableError

from .contracts import (
    SUPPORTED_MULTI_AGENT_MODULES,
    MultiAgentRequest,
    MultiAgentResult,
)


class MultiAgentAdapter:
    """Lazy wrapper over backbone_agents.multi_agent modules."""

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
            self._pkg = importlib.import_module("backbone_agents.multi_agent")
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
                    f"backbone_agents.multi_agent unavailable (strict mode): {self._load_error}"
                ) from exc

    def list_supported(self) -> list[str]:
        """Return supported multi_agent module names."""
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked and not self._allow_fallback:
            raise AdapterUnavailableError(
                self._load_error or "multi_agent backbone not linked"
            )
        return list(SUPPORTED_MULTI_AGENT_MODULES)

    def resolve_module(self, name: str) -> Any:
        """Lazily import a multi_agent module from backbone_agents."""
        if name not in SUPPORTED_MULTI_AGENT_MODULES:
            raise ValueError(f"Unsupported multi_agent module: {name}")
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked or self._pkg is None:
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    self._load_error or "multi_agent backbone not linked"
                )
            return None
        try:
            return importlib.import_module(f"backbone_agents.multi_agent.{name}")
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
                    f"multi_agent module '{name}' unavailable (strict mode): {err}"
                ) from exc
            return None

    def run_module(self, request: MultiAgentRequest) -> MultiAgentResult:
        """Execute a resolved multi_agent module if it exposes a known entrypoint."""
        mod = self.resolve_module(request.module_name)
        if mod is None:
            return MultiAgentResult(
                ok=False,
                module_name=request.module_name,
                error=self._load_error
                or f"multi_agent module '{request.module_name}' not available",
            )
        try:
            for attr in ("run", "execute", "coordinate", "dispatch"):
                fn = getattr(mod, attr, None)
                if callable(fn):
                    return MultiAgentResult(
                        ok=True,
                        module_name=request.module_name,
                        output=fn(request.payload, **request.options),
                    )
            return MultiAgentResult(
                ok=False,
                module_name=request.module_name,
                error="resolved module exposes no callable entrypoint",
            )
        except (RuntimeError, ValueError, TypeError, AttributeError, OSError) as exc:
            err = f"{type(exc).__name__}: {exc}"
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    f"multi_agent execution failed for '{request.module_name}': {err}"
                ) from exc
            return MultiAgentResult(
                ok=False,
                module_name=request.module_name,
                error=err,
            )
