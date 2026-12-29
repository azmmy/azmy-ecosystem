"""Tests for Phase 3-l lazy cross_platform, deployment, framework_adapters, and gateways APIs."""

import sys
import pytest


def test_lazy_imports_do_not_eagerly_load_backbone_submodules() -> None:
    for mod in (
        "azmy.cross_platform",
        "azmy.deployment",
        "azmy.framework_adapters",
        "azmy.gateways",
        "azmy.backbone_real.cross_platform.message_broker",
        "azmy.backbone_real.deployment.script_generator",
        "azmy.backbone_real.framework_adapters.langchain_compiler",
        "azmy.backbone_real.gateways.gateway_registry",
    ):
        sys.modules.pop(mod, None)

    import azmy.cross_platform  # noqa: F401
    import azmy.deployment  # noqa: F401
    import azmy.framework_adapters  # noqa: F401
    import azmy.gateways  # noqa: F401

    assert "azmy.backbone_real.cross_platform.message_broker" not in sys.modules
    assert "azmy.backbone_real.deployment.script_generator" not in sys.modules
    assert "azmy.backbone_real.framework_adapters.langchain_compiler" not in sys.modules
    assert "azmy.backbone_real.gateways.gateway_registry" not in sys.modules


def test_cross_platform_lazy_exports() -> None:
    import azmy.cross_platform as cp_pkg

    for sym in (
        "Message",
        "MessageBroker",
        "QueueGateway",
        "RateLimitedSender",
        "WebhookGateway",
    ):
        assert hasattr(cp_pkg, sym)


def test_deployment_lazy_exports() -> None:
    import azmy.deployment as dep_pkg

    for sym in (
        "SimpleDeploymentConfig",
        "SimpleScriptGenerator",
        "DeploymentConfig",
        "SystemdServiceGenerator",
    ):
        assert hasattr(dep_pkg, sym)


def test_framework_adapters_lazy_exports() -> None:
    import azmy.framework_adapters as fa_pkg

    for sym in ("CrewAICompiler", "LangChainCompiler", "LlamaIndexCompiler"):
        assert hasattr(fa_pkg, sym)


def test_gateways_lazy_exports() -> None:
    import azmy.gateways as gw_pkg

    for sym in (
        "BaseGateway",
        "DatabaseGateway",
        "GatewayRegistry",
        "HTTPGateway",
    ):
        assert hasattr(gw_pkg, sym)


def test_unknown_attr_raises() -> None:
    import azmy.cross_platform as cp_pkg
    import azmy.deployment as dep_pkg
    import azmy.framework_adapters as fa_pkg
    import azmy.gateways as gw_pkg

    with pytest.raises(AttributeError):
        _ = cp_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = dep_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = fa_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = gw_pkg.DoesNotExist
