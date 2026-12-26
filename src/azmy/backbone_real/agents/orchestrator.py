"""المنسق الديناميكي — يربط الفرز بالاختيار بالتنفيذ."""
from __future__ import annotations
from typing import Any, Dict
from .base import BaseAgent
from .classifier import InputClassifier
from .patterns.pattern_selector import PatternSelector
from .patterns.specialist_ref import SpecialistRef


class DynamicOrchestrator(BaseAgent):
    """منسق ديناميكي — يربط الفرز بالاختيار بالتنفيذ."""
    
    def __init__(self) -> None:
        super().__init__(name="DynamicOrchestrator")
        self.classifier = InputClassifier()
        self.pattern_selector = PatternSelector()
    
    def execute(self, input_data: Any) -> Dict[str, Any]:
        """
        تنفيذ التدفق الديناميكي الكامل:
        1. فرز المدخلات
        2. اختيار الباترن (واحد فقط!)
        3. تنفيذ الوكيل المختص
        """
        self.add_step("execute", "Starting dynamic orchestration")
        
        # 1. فرز المدخلات
        classification = self.classifier.classify(input_data)
        self.add_step("classified", f"input_type={classification['input_type']}, task={classification['task']}")
        
        # 2. اختيار الباترن (واحد فقط!)
        pattern_result = self.pattern_selector.select(
            input_type=classification["input_type"],
            task=classification["task"]
        )
        
        if not pattern_result.get("found"):
            self.make_decision("no_pattern_found", f"No pattern for {classification}", confidence=1.0)
            return {
                "classification": classification,
                "pattern": pattern_result,
                "result": None,
                "error": "No matching pattern found",
            }
        
        self.add_step("pattern_selected", f"Selected: {pattern_result['pattern_name']}")
        
        # 3. تنفيذ الوكيل المختص (تحميل كسول عبر SpecialistRef أو مباشر)
        specialist = pattern_result.get("specialist", {})
        if not specialist.get("found"):
            return {
                "classification": classification,
                "pattern": pattern_result,
                "result": None,
                "error": "No specialist found in pattern",
            }
        
        agent_callable = specialist.get("agent_callable")
        if isinstance(agent_callable, SpecialistRef):
            result = self._execute_isolated(agent_callable, input_data)
        elif callable(agent_callable):
            result = agent_callable(input_data)
        else:
            result = None
        
        self.make_decision("orchestration_complete", f"Done with {pattern_result['pattern_name']}", confidence=1.0)
        
        return {
            "classification": classification,
            "pattern": pattern_result,
            "result": result,
        }
    
    def _execute_isolated(self, specialist_ref: SpecialistRef, input_data: Any) -> Any:
        """تنفيذ الوكيل في subprocess معزول (تحميل كسول)."""
        self.add_step("execute_isolated", f"Executing {specialist_ref.class_name} isolated")
        # TODO: تنفيذ فعلي عبر subprocess.run أو similar
        # حالياً نعيد محاكاة نجاح للتأكد من سير التدفق
        return {"status": "isolated_execution_simulated", "ref": specialist_ref.to_dict()}
