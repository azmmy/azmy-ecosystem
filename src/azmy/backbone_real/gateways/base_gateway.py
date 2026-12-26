"""
Base Gateway - واجهة البوابة المجردة
تحدد العقد المعماري لجميع بوابات التكامل المعزولة.
Zero external dependencies.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict

class BaseGateway(ABC):
    @abstractmethod
    def connect(self) -> bool:
        """إنشاء الاتصال"""
        pass

    @abstractmethod
    def disconnect(self) -> bool:
        """إغلاق الاتصال"""
        pass

    @abstractmethod
    def execute(self, *args, **kwargs) -> Dict[str, Any]:
        """تنفيذ العملية المعزولة"""
        pass
