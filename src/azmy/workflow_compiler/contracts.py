"""Contracts for the azmy workflow compiler adapter layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SUPPORTED_WORKFLOW_COMPILER_MODULES: tuple[str, ...] = (
    "specification_parser",
    "workflow_compiler",
    "workflow_ir",
)


@dataclass(frozen=True)
class WorkflowCompilerRequest:
    """Input payload for resolving or running a backbone workflow compiler module."""

    module_name: str
    payload: dict[str, Any] = field(default_factory=dict)
    options: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkflowCompilerResult:
    """Result returned by WorkflowCompilerAdapter operations."""

    ok: bool
    module_name: str
    output: Any = None
    error: str | None = None
