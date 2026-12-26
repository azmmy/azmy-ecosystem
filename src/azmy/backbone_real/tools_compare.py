"""backbone compare — compare two contracts (projects)."""
from __future__ import annotations
import json
try:
    from backbone_agents.paths import get_projects_dir
except ModuleNotFoundError:
    from azmy.backbone_real.paths import get_projects_dir
from pathlib import Path


def _load_contract(project_dir: Path) -> dict | None:
    """Load contracts.json from a project directory."""
    for name in ("contracts.json", "contract.json"):
        f = project_dir / name
        if f.exists():
            try:
                return json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                return None
    return None


def _agent_ids(contract: dict) -> set[str]:
    return {a.get("role_id", "?") for a in contract.get("agents", [])}


def _edge_set(contract: dict) -> set[tuple[str, str]]:
    return {(e.get("from", "?"), e.get("to", "?")) for e in contract.get("edges", [])}


def compare(project1: str, project2: str, projects_dir: Path | None = None) -> dict:
    """Compare two contracts. Returns dict of differences."""
    if projects_dir is None:
        from .paths import get_projects_dir
        projects_dir = get_projects_dir()
    c1 = _load_contract(projects_dir / project1)
    c2 = _load_contract(projects_dir / project2)
    if c1 is None:
        return {"error": f"cannot load contract for {project1}"}
    if c2 is None:
        return {"error": f"cannot load contract for {project2}"}

    md1 = c1.get("project_metadata", {})
    md2 = c2.get("project_metadata", {})
    a1, a2 = _agent_ids(c1), _agent_ids(c2)
    e1, e2 = _edge_set(c1), _edge_set(c2)

    return {
        "project1": project1,
        "project2": project2,
        "pattern": (md1.get("selected_pattern"), md2.get("selected_pattern")),
        "description": (md1.get("description", ""), md2.get("description", "")),
        "agents": {
            "added_in_2": sorted(a2 - a1),
            "removed_in_2": sorted(a1 - a2),
            "common": sorted(a1 & a2),
        },
        "edges": {
            "added_in_2": sorted(e2 - e1),
            "removed_in_2": sorted(e1 - e2),
            "common": sorted(e1 & e2),
        },
    }
