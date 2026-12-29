"""Tests for Phase 3-g lazy docs_generator, templates, assets, and plugins APIs."""

import sys
import pytest


def test_lazy_imports_do_not_eagerly_load_backbone_submodules() -> None:
    for mod in (
        "azmy.docs_generator",
        "azmy.templates",
        "azmy.assets",
        "azmy.plugins",
        "azmy.backbone_real.docs_generator.ast_extractor",
        "azmy.backbone_real.assets.usb_loader",
        "azmy.backbone_real.plugins.manager",
    ):
        sys.modules.pop(mod, None)

    import azmy.assets  # noqa: F401
    import azmy.docs_generator  # noqa: F401
    import azmy.plugins  # noqa: F401
    import azmy.templates  # noqa: F401

    assert "azmy.backbone_real.docs_generator.ast_extractor" not in sys.modules
    assert "azmy.backbone_real.assets.usb_loader" not in sys.modules
    assert "azmy.backbone_real.plugins.manager" not in sys.modules


def test_docs_generator_lazy_exports() -> None:
    import azmy.docs_generator as docs_pkg

    for sym in ("ASTExtractor", "MarkdownRenderer", "DocsSecurityAuditor"):
        assert hasattr(docs_pkg, sym)


def test_templates_lazy_exports() -> None:
    import azmy.templates as templates_pkg

    assert hasattr(templates_pkg, "get_template")


def test_assets_lazy_exports() -> None:
    import azmy.assets as assets_pkg

    for sym in (
        "sha256_file",
        "verify_asset",
        "load_manifest",
        "verify_all_assets",
    ):
        assert hasattr(assets_pkg, sym)


def test_plugins_lazy_exports() -> None:
    import azmy.plugins as plugins_pkg

    for sym in (
        "KernelCapability",
        "CapabilityViolationError",
        "KernelPermissionPolicy",
        "CapabilityVerifier",
        "PluginManager",
        "AddonManifest",
        "RegisteredAddon",
        "AddonRegistry",
        "KernelsBridge",
        "UnifiedGateway",
        "create_unified_system",
    ):
        assert hasattr(plugins_pkg, sym)


def test_unknown_attr_raises() -> None:
    import azmy.assets as assets_pkg
    import azmy.docs_generator as docs_pkg
    import azmy.plugins as plugins_pkg
    import azmy.templates as templates_pkg

    with pytest.raises(AttributeError):
        _ = docs_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = templates_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = assets_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = plugins_pkg.DoesNotExist
