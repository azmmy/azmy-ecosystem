"""AgentContract Adapter — ربط حقيقي مع Backbone."""

from typing import Any


class AgentContractAdapter:
    """محول لـ AgentContract من Backbone مع Lazy Loading."""

    def __init__(self):
        self._contract = None
        self._loaded = False
        self._load_error: str | None = None
        self.backbone_linked: bool = False

    def _lazy_load(self) -> None:
        if self._loaded:
            return
        try:
            from azmy.backbone_real.agent_tools.agent_contract import AgentContract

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
