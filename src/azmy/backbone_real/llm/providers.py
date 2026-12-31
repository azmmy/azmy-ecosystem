"""مزودو LLM — Gemini, OpenAI, Offline."""
from __future__ import annotations
try:
    from backbone_agents.llm.constants import DEFAULT_LLM_MODEL
except ModuleNotFoundError:
    from azmy.backbone_real.llm.constants import DEFAULT_LLM_MODEL
import json
import urllib.request
from typing import Optional


class VertexAIProvider:
    """Google Cloud Vertex AI — يعمل مع OAuth/Service Account."""

    def __init__(self, api_key: str, model: str = DEFAULT_LLM_MODEL, project_id: str = None):
        self.api_key = api_key
        self.model = model
        self.project_id = project_id or "your-project-id"
        self.location = "us-central1"
        self.base_url = (
            f"https://{self.location}-aiplatform.googleapis.com/v1/projects/{self.project_id}"
            f"/locations/{self.location}/publishers/google/models/{model}:generateContent"
        )

    def complete(self, prompt: str, **kwargs) -> str:
        import json
        import urllib.request
        url = self.base_url
        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": kwargs.get("temperature", 0.7)},
        }).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json", "x-goog-api-key": self.api_key},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read())
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            return f"[Vertex AI Error: {e}]"


class GeminiProvider:
    def __init__(self, api_key: str, model: str = DEFAULT_LLM_MODEL):
        self.api_key = api_key
        self.model = model
        self.base_url = f"https://generativelanguage.googleapis.com/v1/models/{model}:generateContent"

    def complete(self, prompt: str, **kwargs) -> str:
        url = self.base_url
        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": kwargs.get("temperature", 0.7)},
        }).encode("utf-8")
        req = urllib.request.Request(
            url, data=payload,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": self.api_key,
            }
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read())
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e:
            return f"[Gemini Error: {e}]"


class OpenAIProvider:
    def __init__(self, api_key: str, model: str = "gpt-4o-mini", base_url: Optional[str] = None):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url or "https://api.openai.com/v1/chat/completions"

    def complete(self, prompt: str, **kwargs) -> str:
        payload = json.dumps({
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": kwargs.get("temperature", 0.7),
        }).encode("utf-8")
        req = urllib.request.Request(self.base_url, data=payload, headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        })
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read())
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            return f"[OpenAI Error: {e}]"


class OfflineProvider:
    def complete(self, prompt: str, **kwargs) -> str:
        return f"[Offline Mode] Received: {prompt[:100]}"
