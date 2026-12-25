from __future__ import annotations

import importlib
import pathlib
import sys

import pytest

BACKBONE_REAL = (
    pathlib.Path(__file__).resolve().parents[1] / "src" / "azmy" / "backbone_real"
)


def _has_live_bus() -> bool:
    if not BACKBONE_REAL.exists():
        return False
    added = False
    resolved = str(BACKBONE_REAL.resolve())
    if resolved not in sys.path:
        sys.path.insert(0, resolved)
        added = True
    try:
        mod = importlib.import_module("backbone_agents.multi_agent.bus")
        return hasattr(mod, "MessageBus")
    except (ImportError, AttributeError, RuntimeError, OSError):
        return False
    finally:
        if added and resolved in sys.path:
            sys.path.remove(resolved)


@pytest.mark.skipif(
    not _has_live_bus(), reason="backbone_real MessageBus not available"
)
def test_negotiation_swarms_init_with_live_backbone_bus() -> None:
    from azmy.swarms.negotiation_bus import NegotiationSwarms

    swarms = NegotiationSwarms(
        bus_id="live-test-bus",
        bus_secret=b"0123456789abcdef0123456789abcdef",
        manager_id="mgr-live-1",
    )
    assert swarms is not None
