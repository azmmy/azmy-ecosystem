"""Tests for Phase 3-j lazy evolve, orchestration, self_healing, and system_audit APIs."""

import sys
import pytest


def test_lazy_imports_do_not_eagerly_load_backbone_submodules() -> None:
    for mod in (
        "azmy.evolve",
        "azmy.orchestration",
        "azmy.self_healing",
        "azmy.system_audit",
        "azmy.backbone_real.evolve.heuristics",
        "azmy.backbone_real.orchestration.agent_registry",
        "azmy.backbone_real.self_healing.agent",
        "azmy.backbone_real.system_audit.bottleneck_detector",
    ):
        sys.modules.pop(mod, None)

    import azmy.evolve  # noqa: F401
    import azmy.orchestration  # noqa: F401
    import azmy.self_healing  # noqa: F401
    import azmy.system_audit  # noqa: F401

    assert "azmy.backbone_real.evolve.heuristics" not in sys.modules
    assert "azmy.backbone_real.orchestration.agent_registry" not in sys.modules
    assert "azmy.backbone_real.self_healing.agent" not in sys.modules
    assert "azmy.backbone_real.system_audit.bottleneck_detector" not in sys.modules


def test_evolve_lazy_exports() -> None:
    import azmy.evolve as evolve_pkg

    for sym in (
        "analyze_with_gemini",
        "resolve_conflicts",
        "apply_plan",
        "analyze",
        "SuggestionType",
        "Suggestion",
        "EvolutionPlan",
    ):
        assert hasattr(evolve_pkg, sym)


def test_orchestration_lazy_exports() -> None:
    import azmy.orchestration as orch_pkg

    for sym in ("AgentProfile", "AgentRegistry", "Task", "TaskDelegator"):
        assert hasattr(orch_pkg, sym)


def test_self_healing_lazy_exports() -> None:
    import azmy.self_healing as heal_pkg

    for sym in (
        "HealingDecision",
        "SelfHealingAgent",
        "SelfCheckResult",
        "self_check",
        "self_log",
        "SelfRepairResult",
        "self_repair",
    ):
        assert hasattr(heal_pkg, sym)


def test_system_audit_lazy_exports() -> None:
    import azmy.system_audit as audit_pkg

    for sym in (
        "BottleneckDetector",
        "CrossModuleProfiler",
        "UnifiedReportGenerator",
        "WorkloadGenerator",
    ):
        assert hasattr(audit_pkg, sym)


def test_unknown_attr_raises() -> None:
    import azmy.evolve as evolve_pkg
    import azmy.orchestration as orch_pkg
    import azmy.self_healing as heal_pkg
    import azmy.system_audit as audit_pkg

    with pytest.raises(AttributeError):
        _ = evolve_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = orch_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = heal_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = audit_pkg.DoesNotExist
