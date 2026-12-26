"""Contracts for the azmy multimodal compilers adapter layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SUPPORTED_MULTIMODAL_COMPILERS: tuple[str, ...] = (
    "document_structure_compiler",
    "table_parser",
    "visual_schema_compiler",
)


@dataclass(frozen=True)
class MultimodalCompilerRequest:
    """Input payload for resolving or running a backbone multimodal compiler."""

    compiler_name: str
    payload: dict[str, Any] = field(default_factory=dict)
    options: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class MultimodalCompilerResult:
    """Result returned by MultimodalCompilersAdapter operations."""

    ok: bool
    compiler_name: str
    output: Any = None
    error: str | None = None
