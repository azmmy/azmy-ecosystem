"""Linter checks for Edge Runtime compatibility — v8.0.

Checks:
- check_no_network_imports: no network-related modules in generated code.
- check_edge_compatible: contract supports edge (pattern + agents).
"""
from __future__ import annotations
import ast
from pathlib import Path


NETWORK_MODULES = {"requests", "urllib", "http", "socket", "aiohttp", "httpx"}


def check_no_network_imports(project: dict, project_dir: Path = None) -> tuple[bool, str]:
    """Ensure generated edge code has no network imports."""
    if project_dir is None:
        return True, "تخطي (لا مجلد)"
    edge_file = project_dir / "generated" / "edge_runtime.py"
    if not edge_file.is_file():
        return True, "تخطي (لا كود Edge مولّد)"
    try:
        tree = ast.parse(edge_file.read_text(encoding="utf-8"))
    except SyntaxError:
        return False, "كود Edge غير صالح نحوياً"
    violations = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in NETWORK_MODULES:
                    violations.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.module.split(".")[0] in NETWORK_MODULES:
                violations.append(node.module)
    if violations:
        return False, f"واردات شبكية في Edge: {violations[:3]}"
    return True, "لا واردات شبكية في Edge"


def check_edge_compatible(project: dict) -> tuple[bool, str]:
    """Ensure contract supports edge (pattern + agents)."""
    pattern = (project.get("project_metadata") or {}).get("selected_pattern", "")
    if pattern not in ("router", "sequential", "debate"):
        return False, f"النمط '{pattern}' غير مدعوم في Edge (المدعوم: router, sequential, debate)"
    agents = project.get("agents", [])
    if not agents:
        return False, "لا وكلاء — Edge يحتاج وكيلاً واحداً على الأقل"
    return True, f"متوافق ({pattern}، {len(agents)} وكيل)"
