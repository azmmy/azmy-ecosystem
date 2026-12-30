"""وكيل تصنيف المدخلات — يحدد نوع المحتوى."""
from pathlib import Path
from typing import Any

from ..base import BaseAgent


# --- CODE_PATTERN_CLASSIFIER_SUPPORT ---


_CODE_MARKERS = (
    "def ",
    "async def ",
    "class ",
    "import ",
    "from ",
    "return ",
    "function ",
    "const ",
    "let ",
    "var ",
    "#include",
    "package ",
    "public class ",
    "console.log(",
)


def _looks_like_code(item) -> bool:
    if not isinstance(item, str):
        return False
    text = item.strip()
    if not text:
        return False
    if any(tok in text for tok in _CODE_MARKERS):
        return True
    lines = text.splitlines()
    code_prefixes = (
        "def ", "class ", "if ", "for ", "while ", "import ", "from ",
    )
    if len(lines) >= 2 and any(
        line.lstrip().startswith(code_prefixes) for line in lines
    ):
        return True
    return False


class ClassifierAgent(BaseAgent):
    """يحلل المدخل لتحديد نوعه (صورة، فيديو، نص، كود، إلخ)."""
    __test__ = False

    def __init__(self):
        super().__init__(name="Classifier")
        self.extensions_map = {
            ".jpg": "image", ".jpeg": "image", ".png": "image",
            ".mp4": "video", ".avi": "video",
            ".pdf": "pdf",
            ".txt": "text", ".md": "text",
            ".py": "code", ".js": "code", ".cpp": "code"
        }

    def _base_classify(self, item: Any) -> str:
        """
        تصنيف عنصر واحد.

        Args:
            item: العنصر المراد تصنيفه (مسار ملف أو نص).

        Returns:
            نوع المدخل (image, video, pdf, text, code, unknown).
        """
        self.add_step("classify", f"Analyzing item: {item}")

        input_type = "unknown"
        if isinstance(item, (str, Path)):
            item_str = str(item).lower()
            for ext, itype in self.extensions_map.items():
                if item_str.endswith(ext):
                    input_type = itype
                    break

        self.make_decision(
            "classified",
            f"Identified as {input_type}",
            confidence=0.9,
        )
        return input_type

    def classify(self, item):
        if _looks_like_code(item):
            return "code"
        return self._base_classify(item)
