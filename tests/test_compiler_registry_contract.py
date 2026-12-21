from __future__ import annotations

import json
from pathlib import Path

__import__("pytest").importorskip("azmy.backbone_real")
from azmy.backbone_real import compilers as c
from azmy.backbone_real.compilers import REGISTRY


def test_registry_contains_all_compilers():
    expected = {
        "autogen",
        "crewai",
        "dspy",
        "edge",
        "haystack",
        "langgraph",
        "llamaindex",
        "pydantic_ai",
        "semantic_kernel",
        "smolagents",
    }
    assert expected <= set(REGISTRY.keys())


def test_functional_generators_remain_accessible():
    assert callable(c.get_dspy_compiler().compile_to_dspy)
    assert callable(c.get_haystack_compiler().compile_to_haystack)
    assert callable(c.get_semantic_kernel_compiler().compile_to_semantic_kernel)


def test_stats_compilers_match_registry():
    stats = json.loads(Path("docs/backbone_stats.json").read_text(encoding="utf-8"))
    assert set(stats["compilers"]) == set(REGISTRY.keys())
