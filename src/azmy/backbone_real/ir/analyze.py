#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contract → IR analysis for Backbone Agents (v4.0b).

This module is the *single* place that understands the raw contracts.json
layout. Every framework compiler (langgraph, pydantic_ai, future) consumes
the resulting IRGraph — never the raw dict.

Design rules:
1. Deterministic: same contract → same IRGraph. No reordering of agents.
2. Tolerant: missing optional keys get safe defaults; only truly
   unusable contracts raise ValueError.
3. Lossless: unknown top-level keys are preserved in `metadata`.
4. Framework-agnostic: this module must never import a compiler.

The function `analyze(contract: dict) -> IRGraph` is the public entry point.
"""
from __future__ import annotations

from typing import Any

from .schema import IRGraph, IRNode, IREdge, ExecutionMode

# Pattern identifiers currently understood by the analyzer.
# The compiler layer remains the authority on which patterns it can emit;
# the analyzer only needs enough knowledge to set `routing_hint`.
_IMPLICIT_ROUTING_PATTERNS = frozenset({"router", "composite"})

# Top-level keys consumed by analyze(); everything else goes to metadata.
_CONSUMED_KEYS = frozenset(
    {"project_metadata", "agents", "artifact_flow", "escalation"}
)


def _normalize_str_tuple(value: Any) -> tuple[str, ...]:
    """Coerce a list/None/str into a tuple[str, ...] of clean strings."""
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    if not isinstance(value, (list, tuple)):
        return (str(value),)
    return tuple(str(x) for x in value if x is not None and str(x).strip() != "")


def _build_node(raw: dict[str, Any]) -> IRNode:
    """Convert one contract agent into an IRNode."""
    rid = raw.get("role_id")
    if not rid:
        raise ValueError("وكيل بدون role_id — عقد غير صالح")

    known = {"role_id", "identity", "in_scope", "out_of_scope", "temperature"}
    extra = tuple((k, v) for k, v in raw.items() if k not in known)

    return IRNode(
        id=str(rid),
        identity=str(raw.get("identity", "")),
        in_scope=_normalize_str_tuple(raw.get("in_scope")),
        out_of_scope=_normalize_str_tuple(raw.get("out_of_scope")),
        temperature=float(raw.get("temperature", 0.7)),
        tools=_normalize_str_tuple(raw.get("tools")),
        extra=extra,
    )


def _build_edge(raw: dict[str, Any]) -> IREdge:
    """Convert one artifact_flow entry into an IREdge."""
    src = raw.get("from")
    dst = raw.get("to")
    if not src or not dst:
        raise ValueError("حافة بدون from/to — عقد غير صالح")
    return IREdge(
        from_id=str(src),
        to_id=str(dst),
        artifact=str(raw.get("artifact", "")),
    )


def analyze(contract: dict[str, Any]) -> IRGraph:
    """Analyze a parsed contracts.json dict and return an IRGraph.

    Args:
        contract: Parsed contracts.json (dict). Must contain
            `project_metadata.name` and `project_metadata.selected_pattern`.

    Returns:
        IRGraph — the single, framework-agnostic source of truth.

    Raises:
        ValueError: if the contract lacks required fields.
    """
    if not isinstance(contract, dict):
        raise ValueError("العقد يجب أن يكون dict")

    meta = contract.get("project_metadata") or {}
    name = meta.get("name")
    pattern = meta.get("selected_pattern")
    if not name:
        raise ValueError("project_metadata.name مفقود — عقد غير صالح")
    if not pattern:
        raise ValueError("project_metadata.selected_pattern مفقود — عقد غير صالح")

    raw_agents = contract.get("agents") or []
    if not isinstance(raw_agents, list):
        raise ValueError("agents يجب أن تكون قائمة")

    nodes = tuple(_build_node(a) for a in raw_agents if isinstance(a, dict))

    raw_flow = contract.get("artifact_flow") or []
    if not isinstance(raw_flow, list):
        raise ValueError("artifact_flow يجب أن تكون قائمة")

    raw_edges = contract.get("edges") or []
    if not isinstance(raw_edges, list):
        raise ValueError("edges يجب أن تكون قائمة")

    # v6.3.1: إذا وُجدت edges (بصيغة from/to)، استخدمها.
    # وإلا، استخدم artifact_flow (بصيغة from/to القديمة).
    if raw_edges:
        edges_from_flow = ()
    else:
        edges_from_flow = tuple(_build_edge(e) for e in raw_flow if isinstance(e, dict) and "from" in e and "to" in e)

    edges_from_edges = tuple(
        IREdge(
            from_id=str(e["from"]),
            to_id=str(e["to"]),
            artifact=str(e.get("condition", "")),
        )
        for e in raw_edges
        if isinstance(e, dict) and "from" in e and "to" in e
    )

    edges = edges_from_flow + edges_from_edges

    # Determine routing hint
    if pattern in _IMPLICIT_ROUTING_PATTERNS and not edges:
        routing_hint = "implicit"
    else:
        routing_hint = "explicit"

    # Preserve escalation and any unconsumed top-level keys
    escalation = tuple((contract.get("escalation") or {}).items())
    metadata = tuple(
        (k, v) for k, v in contract.items() if k not in _CONSUMED_KEYS
    )

    # v8.5: قراءة execution_mode من العقد (Dual-Mode)
    em_raw = contract.get("execution_mode") or {}
    execution_mode = ExecutionMode(
        primary=str(em_raw.get("primary", "local_edge")),
        fallback=str(em_raw.get("fallback", "cloud_if_available")),
        offline_strict=bool(em_raw.get("offline_strict", True)),
    )

    return IRGraph(
        name=str(name),
        pattern=str(pattern),
        description=str(meta.get("description", "")),
        routing_hint=routing_hint,
        nodes=nodes,
        edges=edges,
        execution_mode=execution_mode,
        escalation=escalation,
        metadata=metadata,
    )


__all__ = ["analyze"]
