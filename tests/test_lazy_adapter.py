import pytest

from azmy._lazy_adapter import LazyAdapterError, load_backbone_symbol


class _CustomError(RuntimeError):
    pass


def test_lazy_adapter_missing_module_raises_error_cls(monkeypatch):
    monkeypatch.delitem(
        __import__("sys").modules, "azmy.backbone_real.missing_mod", raising=False
    )
    with pytest.raises(_CustomError, match="missing_mod unavailable"):
        load_backbone_symbol(
            "azmy.backbone_real.missing_mod",
            "Runner",
            error_cls=_CustomError,
        )


def test_lazy_adapter_missing_symbol_raises_error_cls(monkeypatch):
    empty_mod = type("EmptyMod", (), {})()
    monkeypatch.setitem(
        __import__("sys").modules, "azmy.backbone_real.fake_mod", empty_mod
    )
    with pytest.raises(LazyAdapterError, match="Runner missing"):
        load_backbone_symbol("azmy.backbone_real.fake_mod", "Runner")


def test_lazy_adapter_init_failure_raises_error_cls(monkeypatch):
    class BrokenRunner:
        def __init__(self):
            raise ValueError("boom")

    mod = type("BrokenMod", (), {"Runner": BrokenRunner})()
    monkeypatch.setitem(__import__("sys").modules, "azmy.backbone_real.broken_mod", mod)
    with pytest.raises(_CustomError, match="Runner initialization failed"):
        load_backbone_symbol(
            "azmy.backbone_real.broken_mod",
            "Runner",
            error_cls=_CustomError,
        )


def test_lazy_adapter_factory_failure_and_error_passthrough(monkeypatch):
    class DummyRunner:
        pass

    mod = type("DummyMod", (), {"Runner": DummyRunner})()
    monkeypatch.setitem(__import__("sys").modules, "azmy.backbone_real.dummy_mod", mod)
    with pytest.raises(_CustomError, match="Runner initialization failed"):
        load_backbone_symbol(
            "azmy.backbone_real.dummy_mod",
            "Runner",
            error_cls=_CustomError,
            factory=lambda _cls: (_ for _ in ()).throw(RuntimeError("bad factory")),
        )
    with pytest.raises(_CustomError, match="explicit"):
        load_backbone_symbol(
            "azmy.backbone_real.dummy_mod",
            "Runner",
            error_cls=_CustomError,
            factory=lambda _cls: (_ for _ in ()).throw(_CustomError("explicit")),
        )


def test_lazy_adapter_instantiate_false_and_factory_success(monkeypatch):
    class Runner:
        def __init__(self, tag="default"):
            self.tag = tag

    mod = type("OkMod", (), {"Runner": Runner})()
    monkeypatch.setitem(__import__("sys").modules, "azmy.backbone_real.ok_mod", mod)
    assert (
        load_backbone_symbol("azmy.backbone_real.ok_mod", "Runner", instantiate=False)
        is Runner
    )
    inst = load_backbone_symbol(
        "azmy.backbone_real.ok_mod", "Runner", factory=lambda cls: cls("custom")
    )
    assert inst.tag == "custom"
