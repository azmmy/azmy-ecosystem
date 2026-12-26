"""Filesystem and network policy for sandboxed execution."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

SENSITIVE_ENV_KEYS = frozenset({
    "GOOGLE_API_KEY",
    "GEMINI_API_KEY",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "HUGGINGFACE_API_KEY",
    "HF_TOKEN",
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AZURE_API_KEY",
    "LANGSMITH_API_KEY",
    "GITHUB_TOKEN",
    "GITLAB_TOKEN",
})

_SENSITIVE_SUFFIXES = (
    "_KEY",
    "_SECRET",
    "_TOKEN",
    "_PASSWORD",
    "_CREDENTIAL",
    "_SECRET_KEY",
    "_ACCESS_KEY",
    "_PRIVATE_KEY",
    "_PASSWD",
)

_SENSITIVE_PATTERN = re.compile(
    r"(?:^|_)(?:API_KEY|SECRET|TOKEN|PASSWORD|CREDENTIAL|PASSWD|PRIVATE_KEY)$",
    re.IGNORECASE,
)


def is_sensitive_env_key(key: str) -> bool:
    """Return True if an environment variable name matches known or patterned secrets."""
    if not isinstance(key, str) or not key:
        return False
    if key in SENSITIVE_ENV_KEYS or key.upper() in SENSITIVE_ENV_KEYS:
        return True
    upper_key = key.upper()
    if any(upper_key.endswith(suffix) for suffix in _SENSITIVE_SUFFIXES):
        return True
    return bool(_SENSITIVE_PATTERN.search(upper_key))


@dataclass
class SandboxPolicy:
    """Policy for what the sandboxed process can access."""

    allow_read: list = field(default_factory=list)
    allow_write: list = field(default_factory=list)
    allow_network: bool = True

    def filter_env(self, env: dict) -> dict:
        # Always strip sensitive environment variables regardless of allow_network
        # so sandboxed processes do not inherit secrets by default.
        return {k: v for k, v in env.items() if not is_sensitive_env_key(k)}
