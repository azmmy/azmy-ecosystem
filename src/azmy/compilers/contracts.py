"""Contracts for the azmy compilers adapter layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SUPPORTED_COMPILERS: tuple[str, ...] = (
    "autogen",
    "base",
    "crewai",
    "dspy",
    "edge",
    "haystack",
    "langgraph",
    "llamaindex",
    "pydantic_ai",
    "semantic_kernel",
    "smolagents",
    "test_generator",
)

AUXILIARY_COMPILER_MODULES: tuple[str, ...] = (
    "base",
    "test_generator",
)

SUPPORTED_FRAMEWORK_ADAPTERS: tuple[str, ...] = (
    "crewai_compiler",
    "langchain_compiler",
    "llamaindex_compiler",
)


@dataclass(frozen=True)
class CompilerRequest:
    """Input payload for resolving or compiling with a backbone compiler."""

    compiler_name: str
    spec: dict[str, Any] = field(default_factory=dict)
    options: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CompilerResult:
    """Result returned by CompilersAdapter operations."""

    ok: bool
    compiler_name: str
    output: Any = None
    error: str | None = None
