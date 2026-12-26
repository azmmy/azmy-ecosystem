"""مُولّد اختبارات pytest من العقد (v4.3).

ليس CompilerPlugin — بل وحدة منفصلة، تُستدعى من cmd_export عند --tests.
"""
from __future__ import annotations

import json
import pprint
from typing import Any

from ..ir.analyze import analyze


def generate_tests(contract: dict[str, Any], project_name: str) -> str:
    """يُولّد كود pytest للعقد المُعطى.

    Args:
        contract: العقد (dict) — نفس ما يُقرأ من contracts.json.
        project_name: اسم المشروع (للاستخدام في التعليقات).

    Returns:
        نصّ كود Python كامل (str) — جاهز للكتابة في ملف.
    """
    ir = analyze(contract)
    pattern = contract.get("project_metadata", {}).get("selected_pattern", "?")
    n_nodes = len(ir.nodes)
    n_edges = len(ir.edges)

    contract_json = pprint.pformat(contract, indent=2, width=100, sort_dicts=False)

    lines = [
        '"""اختبارات مولّدة تلقائياً لـ ' + project_name + '."""',
        'from __future__ import annotations',
        '',
        'import json',
        '',
        'from backbone_agents.ir.analyze import analyze',
        '',
        '',
        'CONTRACT = ' + contract_json,
        '',
        '',
        'def test_analyze_succeeds() -> None:',
        '    """التحقق من أن analyze() يقبل العقد."""',
        '    ir = analyze(CONTRACT)',
        '    assert ir is not None',
        '',
        '',
        'def test_node_count() -> None:',
        '    """التحقق من عدد العقد في IRGraph."""',
        '    ir = analyze(CONTRACT)',
        '    assert len(ir.nodes) == ' + str(n_nodes),
        '',
        '',
        'def test_edge_count() -> None:',
        '    """التحقق من عدد الحواف في IRGraph."""',
        '    ir = analyze(CONTRACT)',
        '    assert len(ir.edges) == ' + str(n_edges),
        '',
        '',
        'def test_pattern() -> None:',
        '    """التحقق من النمط."""',
        '    assert CONTRACT["project_metadata"]["selected_pattern"] == "' + pattern + '"',
    ]
    return "\n".join(lines) + "\n"
