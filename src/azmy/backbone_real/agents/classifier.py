"""وكيل فرز المدخلات — يحدد نوع المدخل والمهمة المطلوبة."""
from __future__ import annotations
from typing import Any, Dict
from .base import BaseAgent


class InputClassifier(BaseAgent):
    """وكيل فرز المدخلات — يحدد نوع المدخل والمهمة المطلوبة."""
    
    def __init__(self) -> None:
        super().__init__(name="InputClassifier")
    
    def classify(self, input_data: Any) -> Dict[str, str]:
        """
        فرز المدخلات وتحديد نوعها والمهمة المطلوبة.
        
        Args:
            input_data: البيانات المراد فرزها (نص، صورة، كود، ...)
        
        Returns:
            قاموس يحتوي على:
            - input_type: نوع المدخل (image, video, code, text, audio, ...)
            - task: المهمة المطلوبة (analyze, extract, transform, ...)
        
        Example:
            >>> classifier = InputClassifier()
            >>> result = classifier.classify("print('hello')")
            >>> print(result)
            {'input_type': 'code', 'task': 'analyze'}
        """
        self.add_step("classify", "Starting input classification")
        
        # تحويل المدخل إلى نص للتحليل
        text = str(input_data).strip()
        
        # قواعد الفرز البسيطة (يمكن توسيعها لاحقاً باستخدام LLM)
        input_type = self._detect_input_type(text)
        task = self._detect_task(text, input_type)
        
        self.make_decision(
            "classified",
            f"Classified as input_type={input_type}, task={task}",
            confidence=0.85,
            input_type=input_type,
            task=task,
        )
        
        return {
            "input_type": input_type,
            "task": task,
        }
    
    def _detect_input_type(self, text: str) -> str:
        """كشف نوع المدخل بناءً على المحتوى."""
        text_lower = text.lower()
        
        # كود (Python, JavaScript, etc.)
        if any(kw in text for kw in ["def ", "class ", "import ", "function ", "const ", "let "]):
            return "code"
        
        # JSON
        if text.startswith("{") and text.endswith("}"):
            return "json"
        
        # HTML/XML
        if "<html" in text_lower or "<?xml" in text_lower:
            return "markup"
        
        # نص عادي (افتراضي)
        return "text"
    
    def _detect_task(self, text: str, input_type: str) -> str:
        """كشف المهمة المطلوبة بناءً على نوع المدخل والمحتوى."""
        text_lower = text.lower()
        
        # مهام التحليل
        if any(kw in text_lower for kw in ["تحليل", "analyze", "فحص", "check"]):
            return "analyze"
        
        # مهام الاستخراج
        if any(kw in text_lower for kw in ["استخرج", "extract", "استخرج", "pull"]):
            return "extract"
        
        # مهام التحويل
        if any(kw in text_lower for kw in ["حول", "transform", "convert", "غير"]):
            return "transform"
        
        # المهام الافتراضية حسب النوع
        default_tasks = {
            "code": "analyze",
            "json": "parse",
            "markup": "extract",
            "text": "analyze",
        }
        
        return default_tasks.get(input_type, "analyze")
