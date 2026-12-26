"""وكيل انتقاء المختصين — يختار الوكيل المناسب للمهمة."""
from ..base import BaseAgent
from typing import Dict, Any, Callable, Optional, Union
from ..patterns.specialist_ref import SpecialistRef


class SpecialistSelectorAgent(BaseAgent):
    """ينتقي الوكيل المختص بناءً على نوع المدخل والمهمة."""
    __test__ = False
    
    def __init__(self):
        super().__init__(name="SpecialistSelector")
        # قاموس الوكلاء المختصين المسجلين: (input_type, task) -> agent_name
        self._registry: Dict[tuple, str] = {}
        # قاموس الوكلاء الفعليين: agent_name -> callable
        self._agents: Dict[str, Union[Callable, SpecialistRef]] = {}
        
    def register_specialist(self, input_type: str, task: str, agent_name: str, agent_callable: Union[Callable, SpecialistRef]) -> None:
        """
        تسجيل وكيل مختص لنوع مهمة معين.
        
        Args:
            input_type: نوع المدخل (image, video, code, ...)
            task: المهمة المطلوبة (extract_text, security_check, ...)
            agent_name: اسم الوكيل المختص
            agent_callable: دالة الوكيل القابلة للاستدعاء
        """
        self.add_step("register", f"Registering {agent_name} for ({input_type}, {task})")
        self._registry[(input_type, task)] = agent_name
        self._agents[agent_name] = agent_callable
        self.make_decision("registered", f"Agent {agent_name} registered", confidence=1.0)
    
    def select(self, input_type: str, task: str) -> Dict[str, Any]:
        """
        انتقاء الوكيل المختص.
        
        Args:
            input_type: نوع المدخل.
            task: المهمة المطلوبة.
            
        Returns:
            قاموس يحتوي على اسم الوكيل ودالته، أو رسالة عدم وجود وكيل مناسب.
        """
        self.add_step("select", f"Looking for agent for ({input_type}, {task})")
        
        agent_name = self._registry.get((input_type, task))
        
        if agent_name and agent_name in self._agents:
            self.make_decision("selected", f"Selected {agent_name}", confidence=1.0)
            return {
                "found": True,
                "agent_name": agent_name,
                "agent_callable": self._agents[agent_name]
            }
        else:
            self.make_decision("not_found", f"No agent for ({input_type}, {task})", confidence=1.0)
            return {
                "found": False,
                "reason": f"No specialist registered for input_type={input_type}, task={task}"
            }
    
    def list_specialists(self) -> Dict[str, str]:
        """عرض قائمة الوكلاء المختصين المسجلين."""
        return {f"{k[0]}:{k[1]}": v for k, v in self._registry.items()}
