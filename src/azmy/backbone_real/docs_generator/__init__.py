"""وحدة توليد الوثائق النهائية الآمن (Docs Generator Module)"""
from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "ASTExtractor": (".ast_extractor", "ASTExtractor"),
    "DocsSecurityAuditor": (".security_auditor", "DocsSecurityAuditor"),
    "MarkdownRenderer": (".markdown_renderer", "MarkdownRenderer"),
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
