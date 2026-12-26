"""Sandboxed subprocess runner — timeout + rlimit + env filtering."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from .limits import ResourceLimits
from .policy import SandboxPolicy

try:
    import resource as _resource
    _HAS_RLIMIT = hasattr(_resource, "RLIMIT_CPU")
except ImportError:
    _resource = None
    _HAS_RLIMIT = False


def get_enforcement_capabilities() -> dict[str, object]:
    """Return explicit capability status for enforced vs. advisory sandbox controls."""
    return {
        "enforced": {
            "timeout_s": True,
            "env_secret_filtering": True,
            "cpu_s": _HAS_RLIMIT,
            "mem_mb": _HAS_RLIMIT and hasattr(_resource, "RLIMIT_AS"),
        },
        "advisory_only": [
            "allow_read",
            "allow_write",
            "allow_network",
            "no_network",
        ],
    }


def _make_preexec(limits: ResourceLimits):
    """Build preexec_fn applying only explicitly-set limits.

    Lesson 1.71: RLIMIT_AS default=None. Python 3.14 + our imports needs more
    virtual address space than 256MB before user code runs. Setting RLIMIT_AS
    too low causes SIGABRT (exit -6) at interpreter startup, not at user code.
    """
    if not _HAS_RLIMIT:
        return None
    if limits.cpu_s is None and limits.mem_mb is None:
        return None

    def preexec():
        if limits.cpu_s is not None:
            try:
                _resource.setrlimit(
                    _resource.RLIMIT_CPU,
                    (limits.cpu_s, limits.cpu_s),
                )
            except (ValueError, OSError):
                pass
        if limits.mem_mb is not None and hasattr(_resource, "RLIMIT_AS"):
            try:
                mem = limits.mem_mb * 1024 * 1024
                _resource.setrlimit(_resource.RLIMIT_AS, (mem, mem))
            except (ValueError, OSError):
                pass

    return preexec


def run_sandboxed(
    script_path,
    limits=None,
    policy=None,
    dry_run=False,
):
    limits = limits or ResourceLimits()
    policy = policy or SandboxPolicy()
    script_path = Path(script_path)

    cmd = [sys.executable, str(script_path)]
    capabilities = get_enforcement_capabilities()

    if dry_run:
        return {
            "dry_run": True,
            "command": cmd,
            "exit_code": None,
            "stdout": "",
            "stderr": "",
            "timed_out": False,
            "capabilities": capabilities,
        }

    if not script_path.is_file():
        return {
            "dry_run": False,
            "command": cmd,
            "exit_code": 2,
            "stdout": "",
            "stderr": "script not found: " + str(script_path),
            "timed_out": False,
            "capabilities": capabilities,
        }

    env = policy.filter_env(dict(os.environ))
    preexec = _make_preexec(limits)

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=limits.timeout_s,
            env=env,
            preexec_fn=preexec,
        )
        return {
            "dry_run": False,
            "command": cmd,
            "exit_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "timed_out": False,
            "capabilities": capabilities,
        }
    except subprocess.TimeoutExpired as e:
        return {
            "dry_run": False,
            "command": cmd,
            "exit_code": -1,
            "stdout": e.stdout if isinstance(e.stdout, str) else "",
            "stderr": e.stderr if isinstance(e.stderr, str) else "",
            "timed_out": True,
            "capabilities": capabilities,
        }
