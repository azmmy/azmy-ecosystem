"""Lazy unit pipe primitives with side-effect-free registration and deferred loading."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, Optional, Set


@dataclass
class LazyUnitSpec:
    """Specification for a lazily instantiated or callable unit pipe."""

    pipe_id: str
    unit_id: str
    factory: Optional[Callable[[], Any]] = None
    callables: Dict[str, Callable[..., Any]] = field(default_factory=dict)
    allowed_methods: Set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        if not self.pipe_id or not isinstance(self.pipe_id, str):
            raise ValueError("pipe_id must be a non-empty string")
        if not self.unit_id or not isinstance(self.unit_id, str):
            raise ValueError("unit_id must be a non-empty string")
        if self.factory is None and not self.callables:
            raise ValueError("LazyUnitSpec requires either factory or callables")
        if self.factory is not None and not callable(self.factory):
            raise TypeError("factory must be callable when provided")
        for name, fn in self.callables.items():
            if not callable(fn):
                raise TypeError(f"Callable entry {name!r} is not callable")
        self.allowed_methods = set(self.allowed_methods)


class DedicatedUnitPipe:
    """Defers object instantiation or callable binding until invoke() is called."""

    def __init__(self, spec: LazyUnitSpec) -> None:
        if not isinstance(spec, LazyUnitSpec):
            raise TypeError("spec must be a LazyUnitSpec instance")
        self.spec = spec
        self.pipe_id = spec.pipe_id
        self.unit_id = spec.unit_id
        self._instance: Any = None
        self._loaded: bool = False

    @property
    def is_active(self) -> bool:
        """True only after lazy instantiation/activation has actually occurred."""
        return self._loaded

    def _allowed_method_names(self) -> Set[str]:
        if self.spec.allowed_methods:
            return set(self.spec.allowed_methods)
        if self.spec.callables:
            return set(self.spec.callables.keys())
        return set()

    def _ensure_loaded(self) -> Any:
        """Instantiate target lazily without triggering side effects at import/register time."""
        if self._loaded:
            return self._instance

        if self.spec.callables and self.spec.factory is None:
            self._instance = dict(self.spec.callables)
            self._loaded = True
            return self._instance

        assert self.spec.factory is not None
        self._instance = self.spec.factory()
        self._loaded = True
        return self._instance

    def invoke(self, method_name: str, *args: Any, **kwargs: Any) -> Dict[str, Any]:
        """Validate method permission, activate lazily if needed, and execute method."""
        allowed = self._allowed_method_names()
        if allowed and method_name not in allowed:
            return {
                "ok": False,
                "pipe_id": self.pipe_id,
                "unit_id": self.unit_id,
                "error": f"method_not_allowed:{method_name}",
            }

        try:
            target = self._ensure_loaded()
            if isinstance(target, dict):
                fn = target.get(method_name)
                if fn is None or not callable(fn):
                    return {
                        "ok": False,
                        "pipe_id": self.pipe_id,
                        "unit_id": self.unit_id,
                        "error": f"callable_not_found:{method_name}",
                    }
                result = fn(*args, **kwargs)
            else:
                attr = getattr(target, method_name, None)
                if attr is None or not callable(attr):
                    return {
                        "ok": False,
                        "pipe_id": self.pipe_id,
                        "unit_id": self.unit_id,
                        "error": f"method_not_found:{method_name}",
                    }
                result = attr(*args, **kwargs)

            return {
                "ok": True,
                "pipe_id": self.pipe_id,
                "unit_id": self.unit_id,
                "result": result,
            }
        except Exception as exc:
            return {
                "ok": False,
                "pipe_id": self.pipe_id,
                "unit_id": self.unit_id,
                "error": str(exc),
                "error_type": type(exc).__name__,
            }


def build_callable_unit_pipe(
    pipe_id: str,
    unit_id: str,
    callables: Dict[str, Callable[..., Any]],
    allowed_methods: Optional[Iterable[str]] = None,
) -> DedicatedUnitPipe:
    """Create a lazy pipe backed by explicit callables without invoking them on build."""
    methods: Set[str] = set(allowed_methods) if allowed_methods is not None else set(callables.keys())
    spec = LazyUnitSpec(
        pipe_id=pipe_id,
        unit_id=unit_id,
        factory=None,
        callables=dict(callables),
        allowed_methods=methods,
    )
    return DedicatedUnitPipe(spec)


class UnitPipeRegistry:
    """Registry holding lazy unit pipes without activating them upon registration."""

    def __init__(self) -> None:
        self._pipes: Dict[str, DedicatedUnitPipe] = {}

    def register(self, pipe: DedicatedUnitPipe) -> None:
        if not isinstance(pipe, DedicatedUnitPipe):
            raise TypeError("pipe must be a DedicatedUnitPipe instance")
        self._pipes[pipe.pipe_id] = pipe

    def get(self, pipe_id: str) -> Optional[DedicatedUnitPipe]:
        return self._pipes.get(pipe_id)

    def invoke(self, pipe_id: str, method_name: str, *args: Any, **kwargs: Any) -> Dict[str, Any]:
        pipe = self._pipes.get(pipe_id)
        if pipe is None:
            return {
                "ok": False,
                "pipe_id": pipe_id,
                "error": f"pipe_not_found:{pipe_id}",
            }
        return pipe.invoke(method_name, *args, **kwargs)


def register_unit_pipe_with_registries(
    pipe: DedicatedUnitPipe,
    unit_registry: Optional[UnitPipeRegistry] = None,
    orchestration_registry: Optional[Any] = None,
    autonomous_registry: Optional[Any] = None,
) -> Dict[str, Any]:
    """Register a lazy pipe without instantiating or activating its target unit."""
    if not isinstance(pipe, DedicatedUnitPipe):
        raise TypeError("pipe must be a DedicatedUnitPipe instance")

    if unit_registry is not None:
        unit_registry.register(pipe)

    metadata: Dict[str, Any] = {
        "pipe_id": pipe.pipe_id,
        "unit_id": pipe.unit_id,
        "active": pipe.is_active,
        "lazy": True,
        "allowed_methods": sorted(pipe._allowed_method_names()),
    }

    if orchestration_registry is not None:
        if hasattr(orchestration_registry, "register_agent"):
            try:
                orchestration_registry.register_agent(
                    agent_id=pipe.unit_id,
                    capabilities=metadata["allowed_methods"],
                    metadata=metadata,
                )
            except TypeError:
                orchestration_registry.register(pipe.unit_id, metadata)
        elif hasattr(orchestration_registry, "register"):
            orchestration_registry.register(pipe.unit_id, metadata)

    if autonomous_registry is not None and hasattr(autonomous_registry, "register"):
        try:
            autonomous_registry.register(
                agent_id=pipe.unit_id,
                spec=metadata,
            )
        except TypeError:
            try:
                autonomous_registry.register(metadata)
            except TypeError:
                pass

    return metadata
