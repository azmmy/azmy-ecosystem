"""Tests for Phase 3-k lazy cluster, distributed, mesh, and scaling APIs."""

import sys
import pytest


def test_lazy_imports_do_not_eagerly_load_backbone_submodules() -> None:
    for mod in (
        "azmy.cluster",
        "azmy.distributed",
        "azmy.mesh",
        "azmy.scaling",
        "azmy.backbone_real.cluster.orchestrator",
        "azmy.backbone_real.distributed.cluster_manager",
        "azmy.backbone_real.mesh.node",
        "azmy.backbone_real.scaling.integration",
    ):
        sys.modules.pop(mod, None)

    import azmy.cluster  # noqa: F401
    import azmy.distributed  # noqa: F401
    import azmy.mesh  # noqa: F401
    import azmy.scaling  # noqa: F401

    assert "azmy.backbone_real.cluster.orchestrator" not in sys.modules
    assert "azmy.backbone_real.distributed.cluster_manager" not in sys.modules
    assert "azmy.backbone_real.mesh.node" not in sys.modules
    assert "azmy.backbone_real.scaling.integration" not in sys.modules


def test_cluster_lazy_exports() -> None:
    import azmy.cluster as cluster_pkg

    for sym in (
        "ClusterOrchestrator",
        "TaskMessage",
        "ResultMessage",
        "HeartbeatMessage",
    ):
        assert hasattr(cluster_pkg, sym)


def test_distributed_lazy_exports() -> None:
    import azmy.distributed as dist_pkg

    for sym in ("ClusterManager", "NodeInfo", "NodeRegistry", "SecureChannel"):
        assert hasattr(dist_pkg, sym)


def test_mesh_lazy_exports() -> None:
    import azmy.mesh as mesh_pkg

    assert hasattr(mesh_pkg, "MeshNode")


def test_scaling_lazy_exports() -> None:
    import azmy.scaling as scaling_pkg

    assert hasattr(scaling_pkg, "ScalingHub")


def test_unknown_attr_raises() -> None:
    import azmy.cluster as cluster_pkg
    import azmy.distributed as dist_pkg
    import azmy.mesh as mesh_pkg
    import azmy.scaling as scaling_pkg

    with pytest.raises(AttributeError):
        _ = cluster_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = dist_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = mesh_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = scaling_pkg.DoesNotExist
