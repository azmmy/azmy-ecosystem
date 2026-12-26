"""قراءة تكوين LLM من مصادر متعددة."""
from __future__ import annotations
try:
    from backbone_agents.llm.constants import DEFAULT_LLM_MODEL
except ModuleNotFoundError:
    from azmy.backbone_real.llm.constants import DEFAULT_LLM_MODEL
import os
from pathlib import Path
from typing import Optional


def _load_env_file() -> dict:
    # 1. من cwd (جذر المشروع)
    env_file = Path.cwd() / ".env"
    if not env_file.exists():
        # 2. من جذر backbone-agents
        env_file = Path(__file__).parent.parent.parent.parent / ".env"
    if not env_file.exists():
        return {}
    result = {}
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            key, value = line.split("=", 1)
            result[key.strip()] = value.strip().strip('"').strip("'")
    return result


def get_api_key() -> Optional[str]:
    key = os.environ.get("BACKBONE_LLM_API_KEY")
    if key:
        return key
    key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if key:
        return key
    key_file = Path.home() / ".backbone" / "llm.key"
    if key_file.exists():
        return key_file.read_text(encoding="utf-8").strip()
    env_vars = _load_env_file()
    key = env_vars.get("BACKBONE_LLM_API_KEY") or env_vars.get("GOOGLE_API_KEY") or env_vars.get("OPENAI_API_KEY")
    if key:
        return key
    return None


def get_model() -> str:
    model = os.environ.get("BACKBONE_LLM_MODEL")
    if model:
        return model
    env_vars = _load_env_file()
    model = env_vars.get("BACKBONE_LLM_MODEL")
    if model:
        return model
    return DEFAULT_LLM_MODEL


def get_provider() -> str:
    provider = os.environ.get("BACKBONE_LLM_PROVIDER")
    if provider:
        return provider.lower()
    env_vars = _load_env_file()
    provider = env_vars.get("BACKBONE_LLM_PROVIDER")
    if provider:
        return provider.lower()

    # FIX: جلب المفتاح أولاً لتجنب NameError
    key = get_api_key()

    # التحقق من اسم المتغير (أكثر موثوقية من قيمة المفتاح)
    if os.environ.get("GOOGLE_API_KEY") or env_vars.get("GOOGLE_API_KEY"):
        return "gemini"
    # مفاتيح AQ هي الجيل الجديد من Google AI Studio
    if key and (key.startswith("AQ") or key.startswith("AIza")):
        return "gemini"
    if os.environ.get("OPENAI_API_KEY") or env_vars.get("OPENAI_API_KEY"):
        return "openai"

    if not key:
        return "offline"
    if key.startswith("AIza") or "google" in key.lower():
        return "gemini"
    if key.startswith("sk-"):
        return "openai"
    return "openai-compatible"


def get_base_url() -> Optional[str]:
    url = os.environ.get("BACKBONE_LLM_BASE_URL")
    if url:
        return url
    env_vars = _load_env_file()
    return env_vars.get("BACKBONE_LLM_BASE_URL")
