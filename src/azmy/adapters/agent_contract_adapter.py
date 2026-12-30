"""AgentContract Adapter — ربط حقيقي مع Backbone."""

from typing import Any

from azmy.adapters._errors import AdapterUnavailableError


class AgentContractAdapter:
    """محول لـ AgentContract من Backbone مع Lazy Loading."""

    def __init__(self, *, allow_fallback: bool = True) -> None:
        self._contract = None
        self._loaded = False
        self.allow_fallback: bool = allow_fallback
        self._load_error: str | None = None
        self.backbone_linked: bool = False

    def _lazy_load(self) -> None:
        if self._loaded:
            return
        try:
            from azmy.backbone_real.agent_tools.agent_contract import (
                AgentContract,
            )

            self._contract = AgentContract(tool_name="test")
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
            self._contract = None
            self._load_error = str(exc)
            self.backbone_linked = False
            self._contract = None
            self._load_error = str(exc)
            self.backbone_linked = False
            if not self.allow_fallback:
                self._loaded = True
                raise AdapterUnavailableError(str(exc)) from exc
        self._loaded = True

    def validate(self, data: dict[str, Any]) -> dict[str, Any]:
        self._lazy_load()
        if self._contract:
            result = self._contract.validate_input(data)
            if isinstance(result, dict):
                result.setdefault("backbone_linked", self.backbone_linked)
            return result
        return {
            "fallback": True,
            "backbone_linked": self.backbone_linked,
            "error": self._load_error,
        }
