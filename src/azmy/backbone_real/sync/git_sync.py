"""Git-based sync — status / pull / push via subprocess."""
from __future__ import annotations
import subprocess
from pathlib import Path


def _run_git(repo, args, timeout=15):
    try:
        result = subprocess.run(
            ["git", "-C", str(repo)] + args,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        return {"returncode": -1, "stdout": "", "stderr": str(e)}


def sync_git(repo, action="status", remote=None, dry_run=True):
    """Git sync.

    action: status | pull | push
    dry_run: True by default — only status is performed even if action != status.
    """
    repo = Path(repo)

    if not (repo / ".git").exists():
        return {
            "ok": False,
            "error": "not a git repo: " + str(repo),
            "action": action,
            "changes": [],
            "dry_run": dry_run,
        }

    if action == "status":
        r = _run_git(repo, ["status", "--porcelain"])
        if r["returncode"] != 0:
            return {
                "ok": False,
                "error": r["stderr"] or "git status failed",
                "action": "status",
                "changes": [],
                "dry_run": True,
            }
        changes = [ln for ln in r["stdout"].splitlines() if ln.strip()]
        return {
            "ok": True,
            "action": "status",
            "changes": changes,
            "dry_run": True,
        }

    if dry_run:
        return {
            "ok": True,
            "action": action,
            "dry_run": True,
            "changes": [],
            "note": "dry_run: " + action + " not executed",
        }

    if action not in ("pull", "push"):
        return {
            "ok": False,
            "error": "unknown action: " + str(action),
            "action": action,
            "changes": [],
            "dry_run": False,
        }

    if remote is None:
        return {
            "ok": False,
            "error": "remote required for " + action,
            "action": action,
            "changes": [],
            "dry_run": False,
        }

    r = _run_git(repo, [action, remote])
    return {
        "ok": r["returncode"] == 0,
        "action": action,
        "remote": remote,
        "dry_run": False,
        "changes": [],
        "stdout": r["stdout"],
        "stderr": r["stderr"],
    }
