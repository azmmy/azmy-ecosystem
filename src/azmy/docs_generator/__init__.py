"""Lazy public docs_generator API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "ASTExtractor": "azmy.backbone_real.docs_generator.ast_extractor",
    "MarkdownRenderer": "azmy.backbone_real.docs_generator.markdown_renderer",
    "DocsSecurityAuditor": "azmy.backbone_real.docs_generator.security_auditor",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
