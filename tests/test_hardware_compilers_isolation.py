"""Isolation tests for HardwareCompilersAdapter."""

from __future__ import annotations

import pytest

from azmy.adapters._errors import AdapterUnavailableError
from azmy.hardware_compilers import (
    SUPPORTED_HARDWARE_COMPILERS,
    HardwareCompilerRequest,
    HardwareCompilersAdapter,
)


def test_hardware_compilers_fallback_behavior() -> None:
    adapter = HardwareCompilersAdapter(allow_fallback=True)
    adapter._loaded = True
    adapter.backbone_linked = False
    adapter._pkg = None

    assert adapter.list_supported() == list(SUPPORTED_HARDWARE_COMPILERS)
    assert adapter.resolve_module("mlir_dialect_compiler") is None
    result = adapter.run_compiler(
        HardwareCompilerRequest(compiler_name="ptx_sass_analyzer")
    )
    assert result.ok is False
    assert result.compiler_name == "ptx_sass_analyzer"


def test_hardware_compilers_strict_mode_raises() -> None:
    adapter = HardwareCompilersAdapter(allow_fallback=False)
    adapter._loaded = True
    adapter.backbone_linked = False
    adapter._load_error = "ImportError: missing backbone"

    with pytest.raises(AdapterUnavailableError):
        adapter.list_supported()

    with pytest.raises(AdapterUnavailableError):
        adapter.resolve_module("amd_hip_compiler")


def test_hardware_compilers_rejects_unknown_name() -> None:
    adapter = HardwareCompilersAdapter(allow_fallback=True)
    with pytest.raises(ValueError, match="Unsupported hardware compiler"):
        adapter.resolve_module("unknown_hw")
