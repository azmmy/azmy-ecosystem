"""Tests for Phase 3-a lazy CLI, Cache, API, and Interfaces APIs."""

from pathlib import Path
import pytest


def test_cli_lazy_exports_when_package() -> None:
    if Path("src/azmy/cli.py").exists():
        pytest.skip("src/azmy/cli.py exists as a module")
    import azmy.cli as cli

    for sym in (
        "create_parser",
        "main",
        "cmd_agents",
        "cmd_cache",
        "cmd_run",
        "cmd_serve",
        "cmd_status",
    ):
        assert hasattr(cli, sym)


def test_cache_lazy_exports() -> None:
    import azmy.cache as cache

    for sym in (
        "LRUCache",
        "get_cache",
        "compute_hash",
        "get_cached",
        "set_cached",
        "delete_cached",
        "clear_cache",
        "SemanticCache",
        "get_semantic_cache",
    ):
        assert hasattr(cache, sym)


def test_api_lazy_exports() -> None:
    import azmy.api as api

    for sym in (
        "APIGateway",
        "TokenStore",
        "RateLimiter",
        "get_token_store",
        "get_rate_limiter",
    ):
        assert hasattr(api, sym)


def test_interfaces_lazy_exports() -> None:
    import azmy.interfaces as interfaces

    for sym in (
        "CLIController",
        "RealtimeMonitor",
        "LiveDashboard",
        "SecureMetricsReader",
    ):
        assert hasattr(interfaces, sym)


def test_unknown_attr_raises() -> None:
    import azmy.api as api
    import azmy.cache as cache
    import azmy.interfaces as interfaces

    with pytest.raises(AttributeError):
        _ = cache.DoesNotExist
    with pytest.raises(AttributeError):
        _ = api.DoesNotExist
    with pytest.raises(AttributeError):
        _ = interfaces.DoesNotExist
