"""DEFAULT identities — single source of truth.

Rules:
  * Each default lives in ONE place.
  * Tests import the constant — never hardcode the string.
  * Env override: BACKBONE_LLM_MODEL / BACKBONE_COMPILER_MODEL.
"""
import os

# ── Main LLM path (config.py, providers.py) ──────────────────────
DEFAULT_LLM_MODEL: str = os.getenv(
    "BACKBONE_LLM_MODEL",
    "gemini-3.1-flash-lite",
)

# ── Compiler path (compilers/base.py, cli_v4.py) ─────────────────
DEFAULT_COMPILER_MODEL: str = os.getenv(
    "BACKBONE_COMPILER_MODEL",
    "gemini-3.5-flash-lite",
)
