"""Gemini Client — عميل Gemini مبني على SecureLLMClient.

يستخدم SecureLLMClient (TLS + urllib) + endpoint + payload بصيغة Gemini.

Note:
    لا يستخدم google.generativeai (تبعية ثقيلة).
    يستخدم urllib فقط (Zero external dependencies).
"""
from __future__ import annotations
import os
from typing import Any

from .secure_client import SecureLLMClient
from .prompt_guard import PromptGuard
from .rate_limiter import RateLimiter
from .response_validator import ResponseValidator


GEMINI_MODELS = {
    "flash": "gemini-3.5-flash-lite",
    "pro": "gemini-2.0-pro",
    "flash-lite": "gemini-2.0-flash-lite",
}

DEFAULT_MODEL = "gemini-3.5-flash-lite"


class GeminiClient:
    """عميل Gemini — يستخدم SecureLLMClient + صيغة Gemini."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = DEFAULT_MODEL,
        timeout: int = 30,
        max_requests_per_minute: int = 10,
    ):
        if api_key:
            self.api_key = api_key
        else:
            from ..llm.config import get_api_key
            self.api_key = get_api_key() or ""
        self.model = model
        self.endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/"
            f"models/{model}:generateContent"
        )
        self.client = SecureLLMClient(
            api_endpoint=self.endpoint,
            api_key=self.api_key,
            timeout=timeout,
        )
        self.guard = PromptGuard()
        self.limiter = RateLimiter(max_requests_per_minute)
        self.validator = ResponseValidator()

    def query(
        self,
        agent_id: str,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 500,
    ) -> str | None:
        """استعلام Gemini.

        Args:
            agent_id: معرف الوكيل (للـrate limiting).
            prompt: النص المرسل.
            temperature: درجة الحرارة (0-2).
            max_tokens: الحد الأقصى للـtokens.

        Returns:
            النص المسترجع، أو None عند الفشل.
        """
        # 1. Rate limiting
        if not self.limiter.can_send(agent_id):
            return None

        # 2. Prompt guard
        if not self.guard.validate_prompt({"task_description": prompt}):
            return None
        sanitized = self.guard.sanitize_prompt({"task_description": prompt})
        if isinstance(sanitized, dict):
            sanitized = sanitized.get("task_description", prompt)

        # 3. بناء payload بصيغة Gemini
        payload = {
            "contents": [{"parts": [{"text": str(sanitized)}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }

        # 4. إرسال
        self.limiter.record_request(agent_id)
        response = self.client.send_request(payload)

        # 5. استخراج النص
        if not response:
            return None
        try:
            candidates = response.get("candidates", [])
            if not candidates:
                return None
            parts = candidates[0].get("content", {}).get("parts", [])
            if not parts:
                return None
            return parts[0].get("text", "")
        except (KeyError, IndexError, TypeError):
            return None

    def is_available(self) -> bool:
        """هل المفتاح موجود؟"""
        return bool(self.api_key)


__all__ = ["GeminiClient", "GEMINI_MODELS", "DEFAULT_MODEL"]
