from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class SandboxUnavailableError(RuntimeError):
    pass


@dataclass
class SandboxAdapter:
    available: bool
    _runner: Any = None

    def run(self, command: str) -> dict[str, Any]:
        if not self.available or self._runner is None:
            return {"ok": False, "error": "sandbox unavailable"}
        return dict(self._runner.run(command))


def load_sandbox_adapter(allow_fallback: bool = True) -> SandboxAdapter:
    from azmy._lazy_adapter import load_backbone_symbol

    try:
        runner = load_backbone_symbol(
            "azmy.backbone_real.sandbox",
            "SandboxRunner",
            error_cls=SandboxUnavailableError,
        )
    except SandboxUnavailableError:
        if allow_fallback:
            return SandboxAdapter(available=False, _runner=None)
        raise
    return SandboxAdapter(available=True, _runner=runner)


__all__ = ["SandboxAdapter", "SandboxUnavailableError", "load_sandbox_adapter"]
