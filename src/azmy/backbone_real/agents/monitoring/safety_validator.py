"""وكيل التحقق من السلامة — يتحقق من المدخلات قبل المعالجة."""
from ..base import BaseAgent
from pathlib import Path


class SafetyValidator(BaseAgent):
    """يتحقق من سلامة الملفات والمدخلات قبل السماح بمعالجتها."""
    __test__ = False
    
    def __init__(self, max_file_size: int = 10 * 1024 * 1024):  # 10 MB افتراضياً
        super().__init__(name="SafetyValidator")
        self.max_file_size = max_file_size
        
    def validate_file(self, file_path: str) -> dict:
        """
        التحقق من سلامة ملف.
        
        Args:
            file_path: مسار الملف المراد فحصه.
            
        Returns:
            تقرير بالسلامة.
        """
        self.add_step("validate_file", f"Checking safety of {file_path}")
        path = Path(file_path)
        
        if not path.exists():
            self.make_decision("reject", "File does not exist", confidence=1.0)
            return {"safe": False, "reason": "File not found"}
            
        if path.stat().st_size > self.max_file_size:
            self.make_decision("reject", "File exceeds maximum size", confidence=1.0)
            return {"safe": False, "reason": "File too large"}
            
        self.make_decision("approve", "File passed safety checks", confidence=1.0)
        return {"safe": True, "reason": "Passed"}
