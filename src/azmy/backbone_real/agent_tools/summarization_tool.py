"""
Summarization Tool - أداة التلخيص
تلخيص استخراجي (Extractive) يعتمد على تكرار الكلمات.
Zero external dependencies.
"""
import re
import math
from collections import Counter
from typing import Dict, Any
from .agent_contract import AgentContract, ContractField
from .tool_registry import ToolRegistry


class SummarizationTool:
    contract = AgentContract(
        tool_name="summarizer",
        input_schema=[
            ContractField(
                name="text",
                field_type="str",
                required=True,
                description="النص المراد تلخيصه",
            ),
            ContractField(
                name="ratio",
                field_type="float",
                required=False,
                description="نسبة التلخيص (0.1 - 1.0)",
            )
        ],
        output_schema=[
            ContractField(name="summary", field_type="str", required=True),
            ContractField(name="status", field_type="str", required=True)
        ],
        description="Extractive text summarization based on word frequency"
    )

    def execute(self, text: str, ratio: float = 0.3) -> Dict[str, Any]:
        if not text or len(text.strip()) < 50:
            return {"status": "error", "summary": "النص قصير جداً للتلخيص"}

        ratio = max(0.1, min(1.0, ratio))

        # تقسيم النص إلى جمل
        sentences = re.split(r'(?<=[.!?]) +', text)
        if len(sentences) < 3:
            return {"status": "success", "summary": text}

        # حساب تكرار الكلمات (باستثناء كلمات الوقف البسيطة)
        stop_words = {
            "في", "من", "إلى", "على", "و", "هو", "هي",
            "the", "is", "in", "to", "and", "of", "a",
        }
        words = re.findall(r'\b\w+\b', text.lower())
        word_freq = Counter(
            w for w in words if w not in stop_words and len(w) > 2
        )

        if not word_freq:
            return {"status": "success", "summary": text}

        max_freq = max(word_freq.values())

        # تقييم كل جملة
        sentence_scores = {}
        for i, sentence in enumerate(sentences):
            score = 0
            sentence_words = re.findall(r'\b\w+\b', sentence.lower())
            for word in sentence_words:
                if word in word_freq:
                    score += word_freq[word] / max_freq
            sentence_scores[i] = (
                score / len(sentence_words) if sentence_words else 0
            )

        # اختيار أفضل الجمل
        num_sentences = max(1, math.ceil(len(sentences) * ratio))
        top_indices = sorted(
            sentence_scores, key=sentence_scores.get, reverse=True
        )[:num_sentences]
        top_indices.sort()  # الحفاظ على الترتيب الأصلي

        summary = " ".join(sentences[i] for i in top_indices)
        return {"status": "success", "summary": summary}


def register_summarization_tool() -> None:
    """Explicitly register tools from summarization_tool.py on demand."""
    ToolRegistry().register("summarizer", SummarizationTool)
