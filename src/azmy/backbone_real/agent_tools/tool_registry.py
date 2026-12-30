"""
Tool Registry - سجل الأدوات
يسجل ويستدعي الأدوات الوكيلية باستخدام نمط المصنع (Factory Pattern).
Zero external dependencies.
"""
from typing import Dict, Type, Any
from .agent_contract import AgentContract


class ToolRegistry:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ToolRegistry, cls).__new__(cls)
            cls._instance._tools: Dict[str, Type[Any]] = {}
            cls._instance._instances: Dict[str, Any] = {}
        return cls._instance

    def register(self, name: str, tool_class: Type[Any]) -> None:
        """تسجيل فئة أداة جديدة"""
        has_contract = hasattr(tool_class, 'contract')
        valid_contract = has_contract and isinstance(
            tool_class.contract, AgentContract
        )
        if not valid_contract:
            raise ValueError(f"Tool '{name}' must have a valid AgentContract")
        self._tools[name] = tool_class

    def get(self, name: str, **kwargs) -> Any:
        """الحصول على نسخة من الأداة (Singleton per name)"""
        if name not in self._tools:
            raise ValueError(f"Tool '{name}' not registered")

        if name not in self._instances:
            self._instances[name] = self._tools[name](**kwargs)

        return self._instances[name]

    def execute(self, tool_name: str, **kwargs) -> Any:
        """تنفيذ أداة مباشرة مع التحقق من العقد"""
        tool = self.get(tool_name)
        validated_kwargs = tool.contract.validate_input(kwargs)
        return tool.execute(**validated_kwargs)

    def list_tools(self) -> list:
        """قائمة بأسماء الأدوات المسجلة"""
        return list(self._tools.keys())
