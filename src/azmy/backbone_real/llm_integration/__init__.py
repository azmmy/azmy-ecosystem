"""وحدة التكامل الآمن مع النماذج اللغوية الكبيرة (LLM Integration Module)"""
from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "SecureLLMClient": (".secure_client", "SecureLLMClient"),
    "PromptGuard": (".prompt_guard", "PromptGuard"),
    "RateLimiter": (".rate_limiter", "RateLimiter"),
    "ResponseValidator": (".response_validator", "ResponseValidator"),
    "LLMOrchestrator": (".llm_orchestrator", "LLMOrchestrator"),
}

__all__ = list(_LAZY_EXPORTS.keys())


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = _import_module(target[0], package=__name__)
    value = getattr(mod, target[1])
    globals()[name] = value
    return value
