"""
AST Parsers Factory Module.
Provides lazy-loaded access to language-specific parsers.
"""
from __future__ import annotations

from importlib import import_module as _import_module

_LAZY_EXPORTS: dict[str, tuple[str, str | None]] = {
    "langgraph": (".langgraph", None),
    "javascript": (".javascript", None),
    "python": (".python", None),
    "csharp": (".csharp", None),
    "ruby": (".ruby", None),
}

__all__ = [
    "get_langgraph_parser",
    "get_javascript_parser",
    "get_python_parser",
    "get_csharp_parser",
    "get_ruby_parser",
    *_LAZY_EXPORTS.keys(),
]


def get_langgraph_parser():
    from . import langgraph
    return langgraph


def get_javascript_parser():
    """Returns the JS/TS parser module, lazily importing it."""
    from . import javascript
    return javascript


def get_python_parser():
    """Returns the Python parser module, lazily importing it."""
    from . import python
    return python


def get_csharp_parser():
    """Returns the C# parser module, lazily importing it."""
    from . import csharp
    return csharp


def get_ruby_parser():
    """Returns the Ruby parser module, lazily importing it."""
    from . import ruby
    return ruby


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod_name, attr_name = target
    mod = _import_module(mod_name, package=__name__)
    value = mod if attr_name is None else getattr(mod, attr_name)
    globals()[name] = value
    return value
