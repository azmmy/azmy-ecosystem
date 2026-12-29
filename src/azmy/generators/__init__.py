"""Lazy public generators API delegating to backbone_real."""

from importlib import import_module
from typing import Any

_EXPORTS = {
    "get_test_generator": "azmy.backbone_real.generators",
    "get_doc_generator": "azmy.backbone_real.generators",
    "get_integration_test_generator": "azmy.backbone_real.generators",
    "generate_markdown": "azmy.backbone_real.generators.doc_generator",
    "generate_docs_for_file": "azmy.backbone_real.generators.doc_generator",
    "generate_integration_test_skeleton": (
        "azmy.backbone_real.generators.integration_test_generator"
    ),
    "generate_integration_tests_for_file": (
        "azmy.backbone_real.generators.integration_test_generator"
    ),
    "generate_test_skeleton": "azmy.backbone_real.generators.test_generator",
    "generate_tests_for_file": "azmy.backbone_real.generators.test_generator",
}


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is not None:
        mod = import_module(target)
        return getattr(mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
