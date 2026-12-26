"""AST Decompiler — extract contract from generated framework code.

Public API:
    from backbone_agents.ast import decompile
    contract = decompile(source_code, framework="langgraph")
"""
from __future__ import annotations


def decompile(source_code: str, framework: str = "langgraph") -> dict:
    """Extract a contract from generated framework code.

    Args:
        source_code: Python source code (as string).
        framework: "langgraph" (v6.1). Others in v6.2.

    Returns:
        dict: contract, JSON-compatible.

    Raises:
        ValueError: if framework unsupported.
        SyntaxError: if source_code is not valid Python.
    """
    if framework == "langgraph":
        from .parsers.langgraph import parse
        return parse(source_code)
    raise ValueError(
        f"Framework '{framework}' not supported. Available: langgraph"
    )
