"""Tests for Phase 3-h lazy tui, web_ui, and playground APIs."""

import sys
import pytest


def test_lazy_imports_do_not_eagerly_load_backbone_submodules() -> None:
    for mod in (
        "azmy.tui",
        "azmy.web_ui",
        "azmy.playground",
        "azmy.backbone_real.tui.dashboard",
        "azmy.backbone_real.web_ui",
        "azmy.backbone_real.playground.session",
    ):
        sys.modules.pop(mod, None)

    import azmy.playground  # noqa: F401
    import azmy.tui  # noqa: F401
    import azmy.web_ui  # noqa: F401

    assert "azmy.backbone_real.tui.dashboard" not in sys.modules
    assert "azmy.backbone_real.web_ui" not in sys.modules
    assert "azmy.backbone_real.playground.session" not in sys.modules


def test_tui_lazy_exports() -> None:
    import azmy.tui as tui_pkg

    for sym in ("render_events", "render_dashboard", "watch"):
        assert hasattr(tui_pkg, sym)


def test_playground_lazy_exports() -> None:
    import azmy.playground as playground_pkg

    assert hasattr(playground_pkg, "Playground")


def test_unknown_attr_raises() -> None:
    import azmy.playground as playground_pkg
    import azmy.tui as tui_pkg
    import azmy.web_ui as web_ui_pkg

    with pytest.raises(AttributeError):
        _ = tui_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = web_ui_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = playground_pkg.DoesNotExist
