#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IR Schema — Intermediate Representation for Backbone Agents (v4.0b).

The IR is the single source of truth between "contract analysis" and
"code generation". Every compiler (langgraph, pydantic_ai, future ones)
consumes IR, never the raw contract dict. This ensures:

1. Determinism: same contract → same IR → same code.
2. Framework-agnostic: IR mentions no framework.
3. Verifiability: IR is a frozen dataclass; compare by equality.
4. Evolvability: adding a pattern = extending analyze(), not every compiler.

Design notes:
- `frozen=True` prevents accidental mutation across compiler calls.
- Every field has a default to allow partial contracts during iteration.
- `to_dict()` / `from_dict()` for serialization + regression tests.
- `routing_hint` captures how the pattern routes (explicit vs implicit).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class IRNode:
    """One agent in the IR — framework-agnostic representation."""

    id: str
    """Unique identifier from contract (role_id)."""

    identity: str = ""
    """System prompt / identity text."""

    in_scope: tuple[str, ...] = ()
    out_of_scope: tuple[str, ...] = ()

    temperature: float = 0.7

    tools: tuple[str, ...] = ()

    extra: tuple[tuple[str, Any], ...] = ()
    """Reserved keys from the contract, preserved for future compilers."""

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["in_scope"] = list(self.in_scope)
        d["out_of_scope"] = list(self.out_of_scope)
        d["extra"] = dict(self.extra)
        return d


@dataclass(frozen=True)
class IREdge:
    """One directed edge in the artifact flow (may be empty for router)."""

    from_id: str
    to_id: str
    artifact: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ExecutionMode:
    """Dual-Mode execution configuration (v8.5).

    Controls whether the agent runs offline (local edge) or online (cloud),
    and whether network is strictly forbidden.
    """

    primary: str = "local_edge"
    """'local_edge' | 'cloud_api' | 'hybrid'"""

    fallback: str = "cloud_if_available"
    """'cloud_if_available' | 'none'"""

    offline_strict: bool = True
    """If True, any network call is forbidden (Air-Gapped)."""

    def to_dict(self) -> dict:
        return {
            "primary": self.primary,
            "fallback": self.fallback,
            "offline_strict": self.offline_strict,
        }


@dataclass(frozen=True)
class IRGraph:
    """The complete IR for one project — the single source of truth."""

    name: str
    pattern: str
    """'router' | 'debate' | 'sequential' | ... (from selected_pattern)."""

    description: str = ""

    nodes: tuple[IRNode, ...] = ()
    edges: tuple[IREdge, ...] = ()

    routing_hint: str = "explicit"
    """'explicit' (edges present) or 'implicit' (e.g. router via classifier)."""

    execution_mode: ExecutionMode = field(default_factory=ExecutionMode)
    """Dual-Mode execution config (v8.5)."""

    escalation: tuple[tuple[str, Any], ...] = ()
    """Reserved escalation config, preserved as-is."""

    metadata: tuple[tuple[str, Any], ...] = ()
    """Any other top-level contract keys, preserved for future use."""

    def __post_init__(self) -> None:
        # Normalize routing_hint based on edges if user didn't set it
        if self.edges and self.routing_hint == "implicit":
            object.__setattr__(self, "routing_hint", "explicit")

    def node_by_id(self, node_id: str) -> IRNode | None:
        for n in self.nodes:
            if n.id == node_id:
                return n
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "pattern": self.pattern,
            "description": self.description,
            "routing_hint": self.routing_hint,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
            "escalation": dict(self.escalation),
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "IRGraph":
        return cls(
            name=data["name"],
            pattern=data["pattern"],
            description=data.get("description", ""),
            routing_hint=data.get("routing_hint", "explicit"),
            nodes=tuple(
                IRNode(
                    id=n["id"],
                    identity=n.get("identity", ""),
                    in_scope=tuple(n.get("in_scope", ())),
                    out_of_scope=tuple(n.get("out_of_scope", ())),
                    temperature=n.get("temperature", 0.7),
                    tools=tuple(n.get("tools") or ()),
                    extra=tuple((n.get("extra") or {}).items()),
                )
                for n in data.get("nodes", ())
            ),
            edges=tuple(
                IREdge(
                    from_id=e["from_id"],
                    to_id=e["to_id"],
                    artifact=e.get("artifact", ""),
                )
                for e in data.get("edges", ())
            ),
            escalation=tuple((data.get("escalation") or {}).items()),
            metadata=tuple((data.get("metadata") or {}).items()),
        )


__all__ = ["IRNode", "IREdge", "IRGraph"]
