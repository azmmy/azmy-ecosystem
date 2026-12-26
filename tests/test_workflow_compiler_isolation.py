"""Isolation tests for WorkflowCompilerAdapter."""

from __future__ import annotations

import pytest

from azmy.adapters._errors import AdapterUnavailableError
from azmy.workflow_compiler import (
    SUPPORTED_WORKFLOW_COMPILER_MODULES,
    WorkflowCompilerAdapter,
    WorkflowCompilerRequest,
)


def test_workflow_compiler_fallback_behavior() -> None:
    adapter = WorkflowCompilerAdapter(allow_fallback=True)
    adapter._loaded = True
    adapter.backbone_linked = False
    adapter._pkg = None

    assert adapter.list_supported() == list(SUPPORTED_WORKFLOW_COMPILER_MODULES)
    assert adapter.resolve_module("workflow_ir") is None
    result = adapter.run_module(
        WorkflowCompilerRequest(module_name="specification_parser")
    )
    assert result.ok is False
    assert result.module_name == "specification_parser"


def test_workflow_compiler_strict_mode_raises() -> None:
    adapter = WorkflowCompilerAdapter(allow_fallback=False)
    adapter._loaded = True
    adapter.backbone_linked = False
    adapter._load_error = "ImportError: missing backbone"

    with pytest.raises(AdapterUnavailableError):
        adapter.list_supported()

    with pytest.raises(AdapterUnavailableError):
        adapter.resolve_module("workflow_compiler")


def test_workflow_compiler_rejects_unknown_name() -> None:
    adapter = WorkflowCompilerAdapter(allow_fallback=True)
    with pytest.raises(ValueError, match="Unsupported workflow compiler module"):
        adapter.resolve_module("unknown_wf")
