"""
Reasoning Module - محركات الاستدلال المتقدم
"""
from importlib import import_module as _import_module

__version__ = "1.1.0"

_LAZY_EXPORTS = {
    "ThoughtStep": (".chain_of_thought", "ThoughtStep"),
    "ChainOfThought": (".chain_of_thought", "ChainOfThought"),
    "ChainOfThoughtEngine": (".chain_of_thought", "ChainOfThoughtEngine"),
    "ThoughtNode": (".tree_of_thought", "ThoughtNode"),
    "TreeOfThought": (".tree_of_thought", "TreeOfThought"),
    "TreeOfThoughtEngine": (".tree_of_thought", "TreeOfThoughtEngine"),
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
