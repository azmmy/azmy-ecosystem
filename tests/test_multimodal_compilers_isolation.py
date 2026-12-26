"""Isolation tests for MultimodalCompilersAdapter."""

from __future__ import annotations

import pytest

from azmy.adapters._errors import AdapterUnavailableError
from azmy.multimodal_compilers import (
    SUPPORTED_MULTIMODAL_COMPILERS,
    MultimodalCompilerRequest,
    MultimodalCompilersAdapter,
)


def test_multimodal_compilers_fallback_behavior() -> None:
    adapter = MultimodalCompilersAdapter(allow_fallback=True)
    adapter._loaded = True
    adapter.backbone_linked = False
    adapter._pkg = None

    assert adapter.list_supported() == list(SUPPORTED_MULTIMODAL_COMPILERS)
    assert adapter.resolve_module("table_parser") is None
    result = adapter.run_compiler(
        MultimodalCompilerRequest(compiler_name="document_structure_compiler")
    )
    assert result.ok is False
    assert result.compiler_name == "document_structure_compiler"


def test_multimodal_compilers_strict_mode_raises() -> None:
    adapter = MultimodalCompilersAdapter(allow_fallback=False)
    adapter._loaded = True
    adapter.backbone_linked = False
    adapter._load_error = "ImportError: missing backbone"

    with pytest.raises(AdapterUnavailableError):
        adapter.list_supported()

    with pytest.raises(AdapterUnavailableError):
        adapter.resolve_module("visual_schema_compiler")


def test_multimodal_compilers_rejects_unknown_name() -> None:
    adapter = MultimodalCompilersAdapter(allow_fallback=True)
    with pytest.raises(ValueError, match="Unsupported multimodal compiler"):
        adapter.resolve_module("unknown_mm")
