"""وكيل مختص بمعالجة الصور والرؤية."""
from __future__ import annotations
from pathlib import Path
from typing import Any, Dict

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

from ..base import BaseAgent

class VisionAgent(BaseAgent):
    """وكيل مختص بمعالجة الصور."""
    domain = "vision"

    def __init__(self) -> None:
        super().__init__(name="VisionAgent")

    def process(self, item: Any, task: str = "analyze") -> Dict[str, Any]:
        self.add_step("process", f"{self.name} handling task='{task}'")
        target = str(item)
        ext = Path(target).suffix.lower()
        
        result = {"agent": self.name, "domain": self.domain, "task": task, "input": item, "extension": ext}
        
        if task == "get_info" and HAS_PIL and ext in [".jpg", ".jpeg", ".png"]:
            try:
                with Image.open(target) as img:
                    result.update({
                        "width": img.width,
                        "height": img.height,
                        "mode": img.mode,
                        "status": "ok",
                        "method": "PIL"
                    })
            except Exception as e:
                result.update({"status": "error", "error": str(e), "method": "PIL_fallback"})
        else:
            result.update({
                "status": "ok",
                "method": "simulated",
                "note": "Install Pillow for real image analysis" if not HAS_PIL else "Task simulated"
            })
            
        self.make_decision("processed", f"{self.name} completed '{task}'", confidence=0.9, domain=self.domain)
        return result
