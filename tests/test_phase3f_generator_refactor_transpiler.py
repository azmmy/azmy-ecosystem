"""Tests for Phase 3-f lazy generator, generators, refactor, and transpiler APIs."""

import sys
import pytest


def test_lazy_imports_do_not_eagerly_load_backbone_submodules() -> None:
    for mod in (
        "azmy.generator",
        "azmy.generators",
        "azmy.refactor",
        "azmy.transpiler",
        "azmy.backbone_real.generator.agent_generator",
        "azmy.backbone_real.generators.doc_generator",
        "azmy.backbone_real.refactor.auto_patcher",
        "azmy.backbone_real.transpiler.transpiler",
    ):
        sys.modules.pop(mod, None)

    import azmy.generator  # noqa: F401
    import azmy.generators  # noqa: F401
    import azmy.refactor  # noqa: F401
    import azmy.transpiler  # noqa: F401

    assert "azmy.backbone_real.generator.agent_generator" not in sys.modules
    assert "azmy.backbone_real.generators.doc_generator" not in sys.modules
    assert "azmy.backbone_real.refactor.auto_patcher" not in sys.modules
    assert "azmy.backbone_real.transpiler.transpiler" not in sys.modules


def test_generator_lazy_exports() -> None:
    import azmy.generator as generator_pkg

    assert hasattr(generator_pkg, "AgentGenerator")


def test_generators_lazy_exports() -> None:
    import azmy.generators as generators_pkg

    for sym in (
        "get_test_generator",
        "get_doc_generator",
        "get_integration_test_generator",
        "generate_markdown",
        "generate_docs_for_file",
        "generate_integration_test_skeleton",
        "generate_integration_tests_for_file",
        "generate_test_skeleton",
        "generate_tests_for_file",
    ):
        assert hasattr(generators_pkg, sym)


def test_refactor_lazy_exports() -> None:
    import azmy.refactor as refactor_pkg

    for sym in ("PatchSuggestion", "AutoPatcher"):
        assert hasattr(refactor_pkg, sym)


def test_transpiler_lazy_exports() -> None:
    import azmy.transpiler as transpiler_pkg

    for sym in ("transpile", "transpile_file"):
        assert hasattr(transpiler_pkg, sym)


def test_unknown_attr_raises() -> None:
    import azmy.generator as generator_pkg
    import azmy.generators as generators_pkg
    import azmy.refactor as refactor_pkg
    import azmy.transpiler as transpiler_pkg

    with pytest.raises(AttributeError):
        _ = generator_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = generators_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = refactor_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = transpiler_pkg.DoesNotExist
