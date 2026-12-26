"""وكيل قراءة المهمة — يستخرج النية من السياق."""
from ..base import BaseAgent


class TaskReaderAgent(BaseAgent):
    """يقرأ السياق أو الوصف لتحديد المهمة المطلوبة."""
    __test__ = False
    
    def __init__(self):
        super().__init__(name="TaskReader")
        self.keywords_map = {
            "extract": "extract_text",
            "analyze": "analyze",
            "check": "security_check",
            "format": "format_check",
            "test": "run_tests"
        }
        
    def read_task(self, context: str) -> str:
        """
        استخراج المهمة من سياق النص.
        
        Args:
            context: وصف المهمة أو السياق.
            
        Returns:
            اسم المهمة المستخرجة.
        """
        self.add_step("read_task", f"Analyzing context: {context[:50]}...")
        
        context_lower = context.lower()
        task = "unknown"
        for keyword, t_name in self.keywords_map.items():
            if keyword in context_lower:
                task = t_name
                break
                
        self.make_decision("task_identified", f"Identified task: {task}", confidence=0.9)
        return task
