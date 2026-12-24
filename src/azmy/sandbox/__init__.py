from __future__ import annotations

import importlib
import sys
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
    try:
        mod = sys.modules.get("azmy.backbone_real.sandbox")
        if mod is None:
            mod = importlib.import_module("azmy.backbone_real.sandbox")
    except Exception as exc:
        if allow_fallback:
            return SandboxAdapter(available=False, _runner=None)
        raise SandboxUnavailableError("azmy.backbone_real.sandbox unavailable") from exc
    runner_cls = getattr(mod, "SandboxRunner", None)
    if runner_cls is None:
        if allow_fallback:
            return SandboxAdapter(available=False, _runner=None)
        raise SandboxUnavailableError("SandboxRunner missing")
    return SandboxAdapter(available=True, _runner=runner_cls())


__all__ = ["SandboxAdapter", "SandboxUnavailableError", "load_sandbox_adapter"]
