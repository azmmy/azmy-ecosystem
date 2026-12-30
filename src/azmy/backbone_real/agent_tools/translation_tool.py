"""
Translation Tool - أداة الترجمة
أداة ترجمة مبسطة (قاموس مدمج + هيكل قابل للتوسع).
Zero external dependencies.
"""
from typing import Dict, Any
from .agent_contract import AgentContract, ContractField
from .tool_registry import ToolRegistry


class TranslationTool:
    contract = AgentContract(
        tool_name="translator",
        input_schema=[
            ContractField(
                name="text",
                field_type="str",
                required=True,
                description="النص المراد ترجمته",
            ),
            ContractField(
                name="target_lang",
                field_type="str",
                required=True,
                description="اللغة الهدف (مثل: 'en', 'ar')",
            )
        ],
        output_schema=[
            ContractField(
                name="translated_text", field_type="str", required=True
            ),
            ContractField(name="status", field_type="str", required=True)
        ],
        description=(
            "Simple dictionary-based translation with extensible structure"
        )
    )

    def __init__(self):
        # قاموس ترجمة مبسط للتوضيح (يمكن استبداله بـ lazy API call في الإنتاج)
        self._dictionary = {
            "hello": {"ar": "مرحبا", "es": "hola", "fr": "bonjour"},
            "world": {"ar": "عالم", "es": "mundo", "fr": "monde"},
            "agent": {"ar": "وكيل", "es": "agente", "fr": "agent"},
            "system": {"ar": "نظام", "es": "sistema", "fr": "système"}
        }

    def execute(self, text: str, target_lang: str) -> Dict[str, Any]:
        words = text.lower().split()
        translated_words = []

        for word in words:
            clean_word = ''.join(c for c in word if c.isalnum())
            word_entry = self._dictionary.get(clean_word)
            if word_entry and target_lang in word_entry:
                translated_words.append(word_entry[target_lang])
            else:
                translated_words.append(
                    word  # الإبقاء على الكلمة الأصلية إذا لم توجد
                )

        return {
            "status": "success",
            "translated_text": " ".join(translated_words)
        }


def register_translation_tool() -> None:
    """Explicitly register tools from translation_tool.py on demand."""
    ToolRegistry().register("translator", TranslationTool)
