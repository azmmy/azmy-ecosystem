"""Tests for Phase 1-b lazy Router and Ingress APIs."""

import pytest


def test_core_router_lazy_exports() -> None:
    from azmy.core import router

    for sym in ("Intent", "IntentRouter"):
        assert hasattr(router, sym)


def test_domain_ingress_lazy_exports() -> None:
    from azmy.domain import ingress_router

    for sym in ("IncomingPayload", "SimpleIngressIdentityAgent"):
        assert hasattr(ingress_router, sym)


def test_unknown_attr_raises() -> None:
    from azmy.core import router
    from azmy.domain import ingress_router

    with pytest.raises(AttributeError):
        _ = router.DoesNotExist
    with pytest.raises(AttributeError):
        _ = ingress_router.DoesNotExist
