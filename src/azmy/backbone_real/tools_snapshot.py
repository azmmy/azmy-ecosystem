"""backbone snapshot — create a checksum snapshot of a project."""
from __future__ import annotations
import hashlib
try:
    from backbone_agents.paths import get_projects_dir
except ModuleNotFoundError:
    from azmy.backbone_real.paths import get_projects_dir
import json
import time
from pathlib import Path


def _sha256_file(path: Path) -> str:
    """Compute SHA-256 of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot(project: str, projects_dir: Path | None = None,
             output_dir: Path | None = None) -> dict:
    """Create a checksum snapshot of a project."""
    if projects_dir is None:
        from .paths import get_projects_dir
        projects_dir = get_projects_dir()
    if output_dir is None:
        output_dir = projects_dir / project / "snapshots"
    output_dir.mkdir(parents=True, exist_ok=True)

    project_dir = projects_dir / project
    if not project_dir.exists():
        return {"error": f"project not found: {project}"}

    files_to_hash = []
    # contracts.json
    for name in ("contracts.json", "contract.json"):
        f = project_dir / name
        if f.exists():
            files_to_hash.append(f)
            break
    # generated/*
    gen_dir = project_dir / "generated"
    if gen_dir.exists():
        for f in gen_dir.rglob("*.py"):
            files_to_hash.append(f)

    if not files_to_hash:
        return {"error": f"no files to snapshot in {project}"}

    checksums = {}
    for f in files_to_hash:
        rel = f.relative_to(project_dir)
        checksums[str(rel)] = _sha256_file(f)

    ts = time.strftime("%Y%m%d-%H%M%S")
    snapshot_data = {
        "project": project,
        "timestamp": ts,
        "files": checksums,
        "count": len(checksums),
    }
    out_file = output_dir / f"snapshot_{project}_{ts}.json"
    out_file.write_text(json.dumps(snapshot_data, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "project": project,
        "snapshot_file": str(out_file),
        "count": len(checksums),
        "checksums": checksums,
    }
