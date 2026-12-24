from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Any


class SecurityUnavailableError(RuntimeError):
    pass


@dataclass
class SecurityAdapter:
    available: bool
    _service: Any = None

    def verify_token(self, token: str) -> bool:
        if not self.available or self._service is None:
            return False
        return bool(self._service.verify_token(token))


def load_security_adapter(allow_fallback: bool = True) -> SecurityAdapter:
    mod = sys_mod = None
    try:
        import sys

        mod = sys.modules.get("azmy.backbone_real.security")
        if mod is None:
            mod = importlib.import_module("azmy.backbone_real.security")
    except Exception as exc:
        if allow_fallback:
            return SecurityAdapter(available=False, _service=None)
        raise SecurityUnavailableError(
            "azmy.backbone_real.security unavailable"
        ) from exc
    service_cls = getattr(mod, "SecurityService", None)
    if service_cls is None:
        if allow_fallback:
            return SecurityAdapter(available=False, _service=None)
        raise SecurityUnavailableError("SecurityService missing")
    return SecurityAdapter(available=True, _service=service_cls())


__all__ = ["SecurityAdapter", "SecurityUnavailableError", "load_security_adapter"]
