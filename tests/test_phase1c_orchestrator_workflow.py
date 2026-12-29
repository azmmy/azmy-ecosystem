"""Tests for Phase 1-c lazy Orchestrator and Workflow APIs."""

import pytest


def test_orchestrator_backbone_lazy_exports() -> None:
    from azmy.orchestrator import backbone

    for sym in ("AgentProfile", "AgentRegistry", "Task", "TaskDelegator"):
        assert hasattr(backbone, sym)


def test_workflow_engine_backbone_lazy_exports() -> None:
    from azmy.workflow_engine import backbone

    for sym in (
        "WorkflowEngine",
        "WorkflowParser",
        "WorkflowAgentGenerator",
        "CodeTranspiler",
    ):
        assert hasattr(backbone, sym)


def test_workflow_compiler_backbone_lazy_exports() -> None:
    from azmy.workflow_compiler import backbone

    for sym in (
        "SpecificationParser",
        "WorkflowCompiler",
        "WorkflowIR",
        "WorkflowNode",
    ):
        assert hasattr(backbone, sym)


def test_unknown_attr_raises() -> None:
    from azmy.orchestrator import backbone as orch_backbone
    from azmy.workflow_compiler import backbone as comp_backbone
    from azmy.workflow_engine import backbone as eng_backbone

    with pytest.raises(AttributeError):
        _ = orch_backbone.DoesNotExist
    with pytest.raises(AttributeError):
        _ = eng_backbone.DoesNotExist
    with pytest.raises(AttributeError):
        _ = comp_backbone.DoesNotExist
