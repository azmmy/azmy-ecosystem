"""Core Router — تحويل النية إلى أداة."""
from __future__ import annotations
import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class Intent:
    """نية مستخرجة من نص حر."""
    raw: str
    category: str        # "vision", "pdf", "lint", "export", "selfcheck", "schedule", "unknown"
    confidence: float    # 0.0 - 1.0
    entities: dict       # أي مدخلات إضافية
    suggested_tool: str  # اسم الأداة (مطابق لـ cmd_* أو task)


# خرائط الكلمات المفتاحية → الفئة
_KEYWORDS: dict[str, list[str]] = {
    "vision": [
        "صورة", "صور", "رؤية", "كاميرا", "فيديو", "image", "picture", "camera",
        "vision", "tflite", "nnapi", "opencv",
    ],
    "pdf": [
        "pdf", "مستند", "وثيقة", "document", "بي دي إف", "استخرج نص",
    ],
    "lint": [
        "افحص", "تحقق", "lint", "check", "validate", "عقد", "contract",
    ],
    "export": [
        "ولّد", "ترجم", "export", "compile", "generate", "كود", "code",
    ],
    "selfcheck": [
        "افحص نفسك", "selfcheck", "self-check", "شفاء", "heal", "صحة النظام",
    ],
    "schedule": [
        "جدول", "schedule", "كل يوم", "كل ساعة", "موعد", "appointment",
    ],
    "status": [
        "حالة", "status", "أين", "where", "what's up",
    ],
}


def _normalize(text: str) -> str:
    return text.lower().strip()


def _match_category(text: str) -> tuple[str, float]:
    """يُرجع (category, confidence) — الكلمات الأطول لها أولوية أعلى."""
    best_cat = "unknown"
    best_score = 0.0
    for cat, keywords in _KEYWORDS.items():
        score = 0.0
        for kw in keywords:
            if kw in text:
                # كلمة أطول = وزن أكبر (تمنع "افحص" من التغلب على "افحص نفسك")
                score += len(kw)
        if score > best_score:
            best_score = score
            best_cat = cat
    confidence = min(best_score / 10.0, 1.0) if best_score > 0 else 0.0
    return best_cat, confidence


def _extract_entities(text: str) -> dict:
    """استخراج كيانات بسيطة (مسار، رقم، كلمة)."""
    entities: dict = {}
    # مسار ملف
    m = re.search(r"[\w\-./]+\.(pdf|jpg|jpeg|png|py|json)", text, re.IGNORECASE)
    if m:
        entities["file_path"] = m.group(0)
    # أرقام (للجدولة: 02:00)
    m = re.search(r"\b([0-2]?[0-9]):([0-5][0-9])\b", text)
    if m:
        entities["time"] = f"{int(m.group(1)):02d}:{m.group(2)}"
    return entities


class IntentRouter:
    """يحوّل النص الحر إلى Intent."""

    # خرائط الفئة → الأداة المقترحة
    TOOL_MAP: dict[str, str] = {
        "vision": "analyze",
        "pdf": "analyze",
        "lint": "lint",
        "export": "export",
        "selfcheck": "selfcheck",
        "schedule": "schedule",
        "status": "status",
    }

    def route(self, text: str) -> Intent:
        norm = _normalize(text)
        category, confidence = _match_category(norm)
        entities = _extract_entities(norm)
        tool = self.TOOL_MAP.get(category, "")
        return Intent(
            raw=text,
            category=category,
            confidence=confidence,
            entities=entities,
            suggested_tool=tool,
        )
