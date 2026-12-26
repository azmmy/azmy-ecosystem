"""
Gateway Registry - سجل البوابات
يدير إنشاء واسترجاع البوابات باستخدام نمط المصنع (Factory Pattern).
"""
from typing import Dict, Type
from .base_gateway import BaseGateway

class GatewayRegistry:
    def __init__(self):
        self._factories: Dict[str, Type[BaseGateway]] = {}
        self._instances: Dict[str, BaseGateway] = {}

    def register(self, name: str, gateway_class: Type[BaseGateway]) -> None:
        self._factories[name] = gateway_class

    def get(self, name: str, **kwargs) -> BaseGateway:
        if name not in self._factories:
            raise ValueError(f"Gateway '{name}' not registered")
        
        if name not in self._instances:
            self._instances[name] = self._factories[name](**kwargs)
            
        return self._instances[name]

    def disconnect_all(self) -> None:
        for instance in self._instances.values():
            instance.disconnect()
        self._instances.clear()
