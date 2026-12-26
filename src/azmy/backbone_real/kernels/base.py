"""Base lazy kernel abstractions enforcing strict isolation between kernels and add-ons."""
from __future__ import annotations

from abc import ABC, abstractmethod
from importlib import import_module
from typing import Any, Dict, FrozenSet, Optional


class IsolationError(PermissionError):
    """Raised when a kernel attempts to load an add-on or module outside its isolation boundary."""


class BaseKernel(ABC):
    """Lazy-loaded, strictly isolated kernel base class."""

    name: str = "base"
    allowed_addons: FrozenSet[str] = frozenset()

    def __init__(self, allowed_addons: Optional[FrozenSet[str]] = None) -> None:
        self._loaded: bool = False
        self._submodules: Dict[str, Any] = {}
        self._allowed_addons: FrozenSet[str] = (
            allowed_addons if allowed_addons is not None else self.allowed_addons
        )

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    def is_addon_allowed(self, module_path: str) -> bool:
        """Checks whether module_path matches an allowed prefix or exact add-on for this kernel."""
        if not self._allowed_addons:
            return False
        return any(
            module_path == allowed or module_path.startswith(f"{allowed}.")
            for allowed in self._allowed_addons
        )

    def load_module(self, module_path: str) -> Any:
        """Lazily imports and caches an isolated add-on only when permitted."""
        if not self.is_addon_allowed(module_path):
            raise IsolationError(
                f"Kernel '{self.name}' blocked unapproved add-on '{module_path}'"
            )
        if module_path not in self._submodules:
            self._submodules[module_path] = import_module(module_path)
        self._loaded = True
        return self._submodules[module_path]

    @abstractmethod
    def status(self) -> Dict[str, Any]:
        """Returns kernel operational status and isolation state."""
