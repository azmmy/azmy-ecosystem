"""Sandbox module — resource-limited subprocess execution."""

from __future__ import annotations

from importlib import import_module as _import_module

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    "ResourceLimits": (".limits", "ResourceLimits"),
    "SandboxPolicy": (".policy", "SandboxPolicy"),
    "run_sandboxed": (".runner", "run_sandboxed"),
}

__all__ = list(_LAZY_EXPORTS.keys())


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = _import_module(target[0], package=__name__)
    value = getattr(mod, target[1])
    globals()[name] = value
    return value


class SandboxRunner:
    """Thin adapter facade over run_sandboxed."""

    def run(self, command: str) -> dict:
        from azmy.backbone_real.sandbox.runner import run_sandboxed

        result = run_sandboxed(command, dry_run=True)
        if isinstance(result, dict):
            return result
        return {"ok": bool(result), "result": result}
