"""Local sync — atomic copy of contracts with conflict detection."""
from __future__ import annotations
import shutil
from pathlib import Path

from .manifest import Manifest


def sync_local(src, dst, dry_run=False):
    """Copy new contracts from src to dst; detect conflicts; never overwrite.

    Returns dict with keys: dry_run, to_copy, copied, conflicts, unchanged, ok.
    Behavior:
    - to_copy: exists in src, absent in dst
    - unchanged: exists in both, same checksum
    - conflicts: exists in both, different checksums -> NOT copied
    """
    src = Path(src)
    dst = Path(dst)

    if not src.exists():
        return {
            "ok": False,
            "dry_run": dry_run,
            "error": "src not found: " + str(src),
            "to_copy": [],
            "copied": [],
            "conflicts": [],
            "unchanged": [],
        }

    src_manifest = Manifest.build(src)
    dst_manifest = Manifest.build(dst) if dst.exists() else Manifest()

    to_copy = []
    conflicts = []
    unchanged = []
    for rel, digest in src_manifest.entries.items():
        if rel not in dst_manifest:
            to_copy.append(rel)
        elif dst_manifest[rel] == digest:
            unchanged.append(rel)
        else:
            conflicts.append(rel)

    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "to_copy": to_copy,
            "copied": [],
            "conflicts": conflicts,
            "unchanged": unchanged,
        }

    copied = []
    for rel in to_copy:
        src_file = src / rel
        dst_file = dst / rel
        dst_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst_file.with_suffix(dst_file.suffix + ".tmp")
        shutil.copy2(src_file, tmp)
        tmp.replace(dst_file)
        copied.append(rel)

    return {
        "ok": True,
        "dry_run": False,
        "to_copy": to_copy,
        "copied": copied,
        "conflicts": conflicts,
        "unchanged": unchanged,
    }


def sync_projects(projects_dir, backup_dir, dry_run=False):
    """Convenience wrapper: sync all contracts under projects_dir to backup_dir."""
    return sync_local(projects_dir, backup_dir, dry_run=dry_run)
