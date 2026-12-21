from __future__ import annotations

import importlib
import pytest

from azmy.orchestrator import AZMYPipeline


def test_pipeline_exports_and_signature() -> None:
    assert hasattr(AZMYPipeline, "run")


def test_capabilities_includes_workflow_when_available() -> None:
    cap_mod = pytest.importorskip("azmy.bridge.capabilities")
    wrapped = getattr(cap_mod, "WRAPPED_MODULES", None) or getattr(
        cap_mod, "wrapped_modules", None
    )
    if wrapped is not None:
        assert "workflow" in wrapped
