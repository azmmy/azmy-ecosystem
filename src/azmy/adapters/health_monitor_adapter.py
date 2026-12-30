"""HealthMonitorAgent Adapter — ربط حقيقي مع Backbone."""

from typing import Any

from azmy.adapters._errors import AdapterUnavailableError


class HealthMonitorAdapter:
    """محول لـ HealthMonitorAgent من Backbone مع Lazy Loading."""

    def __init__(self, *, allow_fallback: bool = True) -> None:
        self._agent = None
        self._loaded = False
        self.allow_fallback: bool = allow_fallback
        self._load_error: str | None = None
        self.backbone_linked: bool = False

    def _lazy_load(self) -> None:
        if self._loaded:
            return
        try:
            from (
                azmy.backbone_real.agents.monitoring.health_monitor_agent
            ) import (
                HealthMonitorAgent,
            )

            self._agent = HealthMonitorAgent()
            self._load_error = None
            self.backbone_linked = True
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            TypeError,
            ValueError,
            OSError,
        ) as exc:
            self._agent = None
            self._load_error = str(exc)
            self.backbone_linked = False
            self._agent = None
            self._load_error = str(exc)
            self.backbone_linked = False
            if not self.allow_fallback:
                self._loaded = True
                raise AdapterUnavailableError(str(exc)) from exc
        self._loaded = True

    def check_system(self) -> dict[str, Any]:
        self._lazy_load()
        if self._agent:
            result = self._agent.check_system()
            if isinstance(result, dict):
                result.setdefault("backbone_linked", self.backbone_linked)
            return result
        return {
            "healthy": False,
            "fallback": True,
            "backbone_linked": self.backbone_linked,
            "error": self._load_error,
        }
