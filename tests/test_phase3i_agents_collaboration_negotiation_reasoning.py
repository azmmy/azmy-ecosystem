"""Tests for Phase 3-i lazy autonomous_agents, collaboration, negotiation, and reasoning APIs."""

import sys
import pytest


def test_lazy_imports_do_not_eagerly_load_backbone_submodules() -> None:
    for mod in (
        "azmy.autonomous_agents",
        "azmy.collaboration",
        "azmy.negotiation",
        "azmy.reasoning",
        "azmy.backbone_real.autonomous_agents.agent_registry",
        "azmy.backbone_real.collaboration.consensus",
        "azmy.backbone_real.negotiation.secure_bus",
        "azmy.backbone_real.reasoning.chain_of_thought",
    ):
        sys.modules.pop(mod, None)

    import azmy.autonomous_agents  # noqa: F401
    import azmy.collaboration  # noqa: F401
    import azmy.negotiation  # noqa: F401
    import azmy.reasoning  # noqa: F401

    assert "azmy.backbone_real.autonomous_agents.agent_registry" not in sys.modules
    assert "azmy.backbone_real.collaboration.consensus" not in sys.modules
    assert "azmy.backbone_real.negotiation.secure_bus" not in sys.modules
    assert "azmy.backbone_real.reasoning.chain_of_thought" not in sys.modules


def test_autonomous_agents_lazy_exports() -> None:
    import azmy.autonomous_agents as agents_pkg

    for sym in (
        "AgentCodeGenerator",
        "AutonomousAgentRegistry",
        "AgentSpec",
        "AgentSpecParser",
        "ValidationReport",
        "AgentValidator",
    ):
        assert hasattr(agents_pkg, sym)


def test_collaboration_lazy_exports() -> None:
    import azmy.collaboration as collab_pkg

    for sym in ("Vote", "Proposal", "ConsensusEngine"):
        assert hasattr(collab_pkg, sym)


def test_negotiation_lazy_exports() -> None:
    import azmy.negotiation as neg_pkg

    for sym in (
        "Bid",
        "ContractNetManager",
        "MessageType",
        "NegotiationMessage",
        "NegotiationResult",
        "ReplayAttackError",
        "AgentRegistration",
        "SecureNegotiationBus",
    ):
        assert hasattr(neg_pkg, sym)


def test_reasoning_lazy_exports() -> None:
    import azmy.reasoning as reasoning_pkg

    for sym in (
        "ThoughtStep",
        "ChainOfThought",
        "ChainOfThoughtEngine",
        "ThoughtNode",
        "TreeOfThought",
        "TreeOfThoughtEngine",
    ):
        assert hasattr(reasoning_pkg, sym)


def test_unknown_attr_raises() -> None:
    import azmy.autonomous_agents as agents_pkg
    import azmy.collaboration as collab_pkg
    import azmy.negotiation as neg_pkg
    import azmy.reasoning as reasoning_pkg

    with pytest.raises(AttributeError):
        _ = agents_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = collab_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = neg_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = reasoning_pkg.DoesNotExist
