"""Isolation tests for azmy.compilers under sys.meta_path blocking."""

from __future__ import annotations

import sys
from importlib.abc import MetaPathFinder
from importlib.machinery import ModuleSpec
from typing import Any

import pytest

from azmy.adapters._errors import AdapterUnavailableError
from azmy.compilers import (
    SUPPORTED_COMPILERS,
    CompilerRequest,
    CompilersAdapter,
)


class _BlockingFinder(MetaPathFinder):
    """Block imports matching prefixes to test lazy/strict isolation."""

    def __init__(self, blocked_prefixes: tuple[str, ...]) -> None:
        self._blocked_prefixes = blocked_prefixes

    def find_spec(
        self,
        fullname: str,
        path: Any,
        target: Any = None,
    ) -> ModuleSpec | None:
        if any(
            fullname == prefix or fullname.startswith(f"{prefix}.")
            for prefix in self._blocked_prefixes
        ):
            raise ImportError(f"Blocked import during isolation test: {fullname}")
        return None


def _block_compilers_backbone(monkeypatch: pytest.MonkeyPatch) -> None:
    prefixes = ("backbone_agents", "azmy.backbone_real")
    for mod_name in list(sys.modules):
        if any(
            mod_name == prefix or mod_name.startswith(f"{prefix}.")
            for prefix in prefixes
        ):
            monkeypatch.delitem(sys.modules, mod_name, raising=False)
    monkeypatch.setattr(sys, "meta_path", [_BlockingFinder(prefixes), *sys.meta_path])


def test_supported_compilers_count() -> None:
    assert len(SUPPORTED_COMPILERS) == 12
    assert "base" in SUPPORTED_COMPILERS
    assert "test_generator" in SUPPORTED_COMPILERS


def test_compilers_adapter_fallback_mode_under_isolation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _block_compilers_backbone(monkeypatch)
    adapter = CompilersAdapter(allow_fallback=True)
    assert adapter.list_registered() == list(SUPPORTED_COMPILERS)
    assert adapter.get_compiler("base") is None
    result = adapter.compile_spec(CompilerRequest(compiler_name="base"))
    assert result.ok is False


def test_compilers_adapter_strict_mode_raises_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _block_compilers_backbone(monkeypatch)
    adapter = CompilersAdapter(allow_fallback=False)
    with pytest.raises(AdapterUnavailableError):
        adapter._lazy_load()


def test_list_registered_uses_backbone_registry_when_linked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import types

    fake_pkg = types.ModuleType("backbone_agents.compilers")
    fake_pkg.REGISTRY = {"smolagents": object(), "autogen": object()}  # type: ignore[attr-defined]
    fake_pkg.get = lambda name: fake_pkg.REGISTRY[name]  # type: ignore[attr-defined]

    adapter = CompilersAdapter(allow_fallback=False)
    monkeypatch.setattr(adapter, "_loaded", True)
    monkeypatch.setattr(adapter, "backbone_linked", True)
    monkeypatch.setattr(adapter, "_compilers_pkg", fake_pkg)

    assert adapter.list_registered() == ["autogen", "smolagents"]


def test_list_registered_strict_mode_raises_when_unlinked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _block_compilers_backbone(monkeypatch)
    adapter = CompilersAdapter(allow_fallback=False)

    with pytest.raises(AdapterUnavailableError):
        adapter.list_registered()


def test_compile_spec_strict_mode_raises_on_blocked_backbone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _block_compilers_backbone(monkeypatch)
    adapter = CompilersAdapter(allow_fallback=False)

    with pytest.raises(AdapterUnavailableError):
        adapter.compile_spec(
            CompilerRequest(compiler_name="langgraph", spec={"nodes": []})
        )


def test_compile_spec_strict_mode_raises_on_compiler_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FailingCompiler:
        def compile(self, spec: dict[str, object], **options: object) -> object:
            raise RuntimeError("boom during compile")

    adapter = CompilersAdapter(allow_fallback=False)
    monkeypatch.setattr(adapter, "get_compiler", lambda _name: _FailingCompiler())

    with pytest.raises(AdapterUnavailableError, match="boom during compile"):
        adapter.compile_spec(CompilerRequest(compiler_name="edge", spec={"graph": {}}))


def test_compile_spec_fallback_mode_returns_error_on_failure_and_non_callable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FailingCompiler:
        def compile(self, spec: dict[str, object], **options: object) -> object:
            raise ValueError("invalid spec")

    adapter = CompilersAdapter(allow_fallback=True)

    monkeypatch.setattr(adapter, "get_compiler", lambda _name: _FailingCompiler())
    failed = adapter.compile_spec(CompilerRequest(compiler_name="dspy", spec={}))
    assert failed.ok is False
    assert failed.error is not None
    assert "invalid spec" in failed.error

    monkeypatch.setattr(adapter, "get_compiler", lambda _name: object())
    non_callable = adapter.compile_spec(CompilerRequest(compiler_name="base", spec={}))
    assert non_callable.ok is False
    assert non_callable.error is not None


@pytest.mark.parametrize("compiler_name", ("base", "test_generator"))
def test_auxiliary_modules_fallback_mode_get_and_compile(
    monkeypatch: pytest.MonkeyPatch,
    compiler_name: str,
) -> None:
    import types

    fake_pkg = types.ModuleType("backbone_agents.compilers")
    fake_pkg.REGISTRY = {"autogen": object()}  # type: ignore[attr-defined]

    def _raise_missing(name: str) -> object:
        raise KeyError(f"{name} is not registered")

    fake_pkg.get = _raise_missing  # type: ignore[attr-defined]

    adapter = CompilersAdapter(allow_fallback=True)
    monkeypatch.setattr(adapter, "_loaded", True)
    monkeypatch.setattr(adapter, "backbone_linked", True)
    monkeypatch.setattr(adapter, "_compilers_pkg", fake_pkg)

    assert adapter.get_compiler(compiler_name) is None
    result = adapter.compile_spec(
        CompilerRequest(compiler_name=compiler_name, spec={"mode": "aux"})
    )
    assert result.ok is False
    assert result.error is not None


@pytest.mark.parametrize("compiler_name", ("base", "test_generator"))
def test_auxiliary_modules_strict_mode_raises_unavailable(
    monkeypatch: pytest.MonkeyPatch,
    compiler_name: str,
) -> None:
    import types

    fake_pkg = types.ModuleType("backbone_agents.compilers")
    fake_pkg.REGISTRY = {"autogen": object()}  # type: ignore[attr-defined]

    def _raise_missing(name: str) -> object:
        raise KeyError(f"{name} is not registered")

    fake_pkg.get = _raise_missing  # type: ignore[attr-defined]

    adapter = CompilersAdapter(allow_fallback=False)
    monkeypatch.setattr(adapter, "_loaded", True)
    monkeypatch.setattr(adapter, "backbone_linked", True)
    monkeypatch.setattr(adapter, "_compilers_pkg", fake_pkg)

    with pytest.raises(AdapterUnavailableError):
        adapter.get_compiler(compiler_name)

    with pytest.raises(AdapterUnavailableError):
        adapter.compile_spec(
            CompilerRequest(compiler_name=compiler_name, spec={"mode": "aux"})
        )


def test_compile_spec_success_forwards_options_and_returns_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: list[tuple[dict[str, object], dict[str, object]]] = []

    class _CallableCompiler:
        def compile(
            self, spec: dict[str, object], **options: object
        ) -> dict[str, object]:
            captured.append((dict(spec), dict(options)))
            return {"compiled": True, "node_count": len(spec.get("nodes", []))}

    adapter = CompilersAdapter(allow_fallback=False)
    monkeypatch.setattr(adapter, "get_compiler", lambda _name: _CallableCompiler())

    request = CompilerRequest(
        compiler_name="langgraph",
        spec={"nodes": ["start", "end"]},
        options={"optimize": True, "target": "graph"},
    )
    result = adapter.compile_spec(request)

    assert result.ok is True
    assert result.error is None
    assert result.output == {"compiled": True, "node_count": 2}
    assert captured == [
        ({"nodes": ["start", "end"]}, {"optimize": True, "target": "graph"})
    ]


def test_auxiliary_compiler_modules_contract_matches_supported_compilers() -> None:
    from azmy.compilers import AUXILIARY_COMPILER_MODULES, SUPPORTED_COMPILERS

    assert AUXILIARY_COMPILER_MODULES == ("base", "test_generator")
    assert len(SUPPORTED_COMPILERS) == 12
    assert set(AUXILIARY_COMPILER_MODULES).issubset(SUPPORTED_COMPILERS)


def test_compile_spec_callable_compiler_with_empty_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: list[tuple[dict[str, object], dict[str, object]]] = []

    class _DunderCallCompiler:
        def __call__(
            self,
            spec: dict[str, object],
            **options: object,
        ) -> dict[str, object]:
            captured.append((dict(spec), dict(options)))
            return {"via": "__call__", "keys": sorted(spec.keys())}

    adapter = CompilersAdapter(allow_fallback=False)
    monkeypatch.setattr(adapter, "get_compiler", lambda _name: _DunderCallCompiler())

    request = CompilerRequest(
        compiler_name="smolagents",
        spec={"prompt": "hello"},
        options={},
    )
    result = adapter.compile_spec(request)

    assert result.ok is True
    assert result.error is None
    assert result.output == {"via": "__call__", "keys": ["prompt"]}
    assert captured == [({"prompt": "hello"}, {})]
