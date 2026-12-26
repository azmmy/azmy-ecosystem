"""Contracts for the azmy hardware compilers adapter layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SUPPORTED_HARDWARE_COMPILERS: tuple[str, ...] = (
    "amd_hip_compiler",
    "mlir_dialect_compiler",
    "ptx_sass_analyzer",
    "spirv_opencl_compiler",
)


@dataclass(frozen=True)
class HardwareCompilerRequest:
    """Input payload for resolving or running a backbone hardware compiler."""

    compiler_name: str
    payload: dict[str, Any] = field(default_factory=dict)
    options: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class HardwareCompilerResult:
    """Result returned by HardwareCompilersAdapter operations."""

    ok: bool
    compiler_name: str
    output: Any = None
    error: str | None = None
