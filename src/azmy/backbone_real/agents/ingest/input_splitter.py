"""وكيل تقسيم المدخلات — يفصل العناصر المتعددة."""
from ..base import BaseAgent
from typing import List, Any


class InputSplitter(BaseAgent):
    """يقسم المدخلات المركبة إلى عناصر فردية للمعالجة."""
    __test__ = False
    
    def __init__(self):
        super().__init__(name="InputSplitter")
        
    def split(self, inputs: Any) -> List[Any]:
        """
        تقسيم المدخلات.
        
        Args:
            inputs: المدخلات (قد تكون قائمة، قاموساً، أو عنصراً واحداً).
            
        Returns:
            قائمة بالعناصر الفردية.
        """
        self.add_step("split_inputs", f"Processing input type: {type(inputs).__name__}")
        
        if isinstance(inputs, list):
            self.make_decision("split_list", f"Split {len(inputs)} items", confidence=1.0)
            return inputs
        elif isinstance(inputs, dict) and "items" in inputs:
            items = inputs["items"]
            self.make_decision("split_dict", f"Split {len(items)} items from dict", confidence=1.0)
            return items if isinstance(items, list) else [items]
        else:
            self.make_decision("single_item", "Input is a single item", confidence=1.0)
            return [inputs]
