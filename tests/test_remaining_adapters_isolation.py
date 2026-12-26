"""Isolation checks for llm_integration, workflow, kernels, and content_creator."""

from __future__ import annotations

import sys
from collections.abc import Sequence
from importlib.abc import MetaPathFinder
from importlib.machinery import ModuleSpec

import pytest

from azmy.adapters.content_creator import _resolve_optional_bridge_status
from azmy.kernels.kernel_adapter import BackboneKernelsAdapter
from azmy.llm_integration.adapter import LLMIntegrationAdapter
from azmy.workflow.engine_adapter import BackboneWorkflowAdapter

_BLOCKED_PREFIXES = ("azmy.backbone_real", "backbone_agents")


class _BlockingFinder(MetaPathFinder):
    def find_spec(
        self,
        fullname: str,
        path: Sequence[str] | None,
        target=None,
    ) -> ModuleSpec | None:
        if fullname in _BLOCKED_PREFIXES or fullname.startswith(
            tuple(f"{p}." for p in _BLOCKED_PREFIXES)
        ):
            raise ModuleNotFoundError(f"Blocked optional dependency: {fullname}")
        return None


def _block_backbone_imports(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in [
        mod
        for mod in list(sys.modules)
        if mod in _BLOCKED_PREFIXES
        or mod.startswith(tuple(f"{p}." for p in _BLOCKED_PREFIXES))
    ]:
        monkeypatch.delitem(sys.modules, name, raising=False)

    monkeypatch.setattr(sys, "meta_path", [_BlockingFinder(), *sys.meta_path])


def test_content_creator_optional_bridge_status_isolated(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _block_backbone_imports(monkeypatch)
    status = _resolve_optional_bridge_status(True)
    assert status is None or isinstance(status, str)


def test_workflow_adapter_fails_explicitly_when_blocked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _block_backbone_imports(monkeypatch)
    with pytest.raises(ImportError):
        BackboneWorkflowAdapter()


def test_kernels_adapter_fails_explicitly_when_blocked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _block_backbone_imports(monkeypatch)
    with pytest.raises(ImportError):
        BackboneKernelsAdapter()


def test_llm_adapter_default_fallback_contract(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _block_backbone_imports(monkeypatch)
    adapter = LLMIntegrationAdapter(api_endpoint="http://localhost", api_key="test")
    adapter._lazy_load()
    assert adapter.backbone_linked is False
    assert adapter._load_error is not None


def test_llm_adapter_strict_mode_raises_adapter_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from azmy.adapters._errors import AdapterUnavailableError

    _block_backbone_imports(monkeypatch)
    adapter = LLMIntegrationAdapter(
        api_endpoint="http://localhost",
        api_key="test",
        allow_fallback=False,
    )
    with pytest.raises(AdapterUnavailableError):
        adapter._lazy_load()
