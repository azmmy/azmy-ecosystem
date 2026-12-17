"""Content Creator Adapter - النسخة المُصححة والموحدة"""
from typing import Optional, Dict, Any
from dataclasses import dataclass

@dataclass
class ScriptResult:
    content: str
    metadata: Dict[str, Any]
    success: bool = True
    
    def render(self) -> str:
        return self.content

class VideoScriptStudioAgent:
    def __init__(self, provider: str = "gemini", api_key: Optional[str] = None):
        self.provider = provider
        self.api_key = api_key

    def process(self, topic: str, tone: str = "مهني", duration: str = "60s", **kwargs) -> ScriptResult:
        """الواجهة الرئيسية الموحدة لجميع الوكلاء"""
        if not topic or not isinstance(topic, str):
            raise ValueError("topic يجب أن يكون نصاً غير فارغ")
        
        script_content = f"🎬 سيناريو: {topic}\n⏱️ المدة: {duration}\n🎨 النبرة: {tone}\n\n[محتوى الفيديو هنا...]"
        
        return ScriptResult(
            content=script_content,
            metadata={"topic": topic, "provider": self.provider}
        )
    
    def run(self, *args, **kwargs) -> ScriptResult:
        """للحفاظ على التوافق مع الإصدارات القديمة (Deprecated)"""
        import warnings
        warnings.warn("run() deprecated, use process() instead", DeprecationWarning, stacklevel=2)
        return self.process(*args, **kwargs)
