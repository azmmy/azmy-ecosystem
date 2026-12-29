"""Tests for Phase 3-d lazy backup, sync, stream, and ipc APIs."""

import pytest


def test_backup_lazy_exports() -> None:
    import azmy.backup as backup

    assert hasattr(backup, "AgentBackupSystem")


def test_sync_lazy_exports() -> None:
    import azmy.sync as sync

    for sym in ("sync_git", "sync_local", "sync_projects", "Manifest"):
        assert hasattr(sync, sym)


def test_stream_lazy_exports() -> None:
    import azmy.stream as stream

    for sym in ("FrameDropper", "LatencyMonitor", "RingBuffer"):
        assert hasattr(stream, sym)


def test_ipc_lazy_exports() -> None:
    import azmy.ipc as ipc

    assert hasattr(ipc, "SharedMemoryBus")


def test_unknown_attr_raises() -> None:
    import azmy.backup as backup
    import azmy.ipc as ipc
    import azmy.stream as stream
    import azmy.sync as sync

    with pytest.raises(AttributeError):
        _ = backup.DoesNotExist
    with pytest.raises(AttributeError):
        _ = sync.DoesNotExist
    with pytest.raises(AttributeError):
        _ = stream.DoesNotExist
    with pytest.raises(AttributeError):
        _ = ipc.DoesNotExist
