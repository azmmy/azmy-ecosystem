"""Tests for Phase 3-n lazy profiler, schema, sensors, and simulator APIs."""

import sys
import pytest


def test_lazy_imports_do_not_eagerly_load_backbone_submodules() -> None:
    for mod in (
        "azmy.profiler",
        "azmy.schema",
        "azmy.sensors",
        "azmy.simulator",
        "azmy.backbone_real.profiler.analyzer",
        "azmy.backbone_real.sensors.camera",
        "azmy.backbone_real.simulator.simulator",
    ):
        sys.modules.pop(mod, None)

    import azmy.profiler  # noqa: F401
    import azmy.schema  # noqa: F401
    import azmy.sensors  # noqa: F401
    import azmy.simulator  # noqa: F401

    assert "azmy.backbone_real.profiler.analyzer" not in sys.modules
    assert "azmy.backbone_real.sensors.camera" not in sys.modules
    assert "azmy.backbone_real.simulator.simulator" not in sys.modules


def test_profiler_lazy_exports() -> None:
    import azmy.profiler as prof_pkg

    for sym in (
        "profile",
        "compute_quantitative_metrics",
        "render_md",
        "render_json",
        "save",
        "compare",
    ):
        assert hasattr(prof_pkg, sym)


def test_sensors_lazy_exports() -> None:
    import azmy.sensors as sensors_pkg

    for sym in (
        "Camera",
        "GPS",
        "IMU",
        "Mic",
        "ThermalCamera",
        "AcceleratedVision",
    ):
        assert hasattr(sensors_pkg, sym)


def test_simulator_lazy_exports() -> None:
    import azmy.simulator as sim_pkg

    assert hasattr(sim_pkg, "simulate")


def test_unknown_attr_raises() -> None:
    import azmy.profiler as prof_pkg
    import azmy.schema as schema_pkg
    import azmy.sensors as sensors_pkg
    import azmy.simulator as sim_pkg

    with pytest.raises(AttributeError):
        _ = prof_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = schema_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = sensors_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = sim_pkg.DoesNotExist
