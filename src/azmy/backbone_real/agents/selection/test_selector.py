"""وكيل انتقاء الاختبارات — يختار الاختبارات المناسبة للمدخل المحدد."""
from ..base import BaseAgent
from typing import Dict, Any, List


class TestSelectorAgent(BaseAgent):
    """ينتقي الاختبارات المناسبة بناءً على نوع المدخل والمهمة."""
    __test__ = False
    
    def __init__(self):
        super().__init__(name="TestSelector")
        # قاموس الاختبارات المصنفة: (input_type, task) -> [test_files]
        self._test_registry: Dict[tuple, List[str]] = {}
        
    def register_tests(self, input_type: str, task: str, test_files: List[str]) -> None:
        """
        تسجيل اختبارات لنوع مهمة معين.
        
        Args:
            input_type: نوع المدخل (image, video, code, ...)
            task: المهمة المطلوبة (extract_text, security_check, ...)
            test_files: قائمة ملفات الاختبارات المناسبة
        """
        self.add_step("register_tests", f"Registering tests for ({input_type}, {task})")
        self._test_registry[(input_type, task)] = test_files
        self.make_decision("registered", f"Tests registered for ({input_type}, {task})", confidence=1.0)
    
    def select(self, input_type: str, task: str) -> Dict[str, Any]:
        """
        انتقاء الاختبارات المناسبة.
        
        Args:
            input_type: نوع المدخل.
            task: المهمة المطلوبة.
            
        Returns:
            قاموس يحتوي على قائمة ملفات الاختبارات المنتقاة.
        """
        self.add_step("select_tests", f"Looking for tests for ({input_type}, {task})")
        
        test_files = self._test_registry.get((input_type, task), [])
        
        if test_files:
            self.make_decision("selected", f"Selected {len(test_files)} tests", confidence=1.0)
            return {
                "found": True,
                "test_files": test_files,
                "count": len(test_files)
            }
        else:
            self.make_decision("not_found", f"No tests for ({input_type}, {task})", confidence=1.0)
            return {
                "found": False,
                "test_files": [],
                "count": 0,
                "reason": f"No tests registered for input_type={input_type}, task={task}"
            }
    
    def list_registered_tests(self) -> Dict[str, List[str]]:
        """عرض قائمة الاختبارات المسجلة."""
        return {f"{k[0]}:{k[1]}": v for k, v in self._test_registry.items()}
