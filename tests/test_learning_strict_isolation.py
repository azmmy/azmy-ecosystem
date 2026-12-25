import builtins
import sys

import pytest

from azmy.learning.adapter import LearningAdapter, LearningUnavailableError


def test_learning_adapter_strict_raises_when_backbone_absent(monkeypatch):
    blocked_prefixes = ("azmy.backbone_real.learning",)
    for mod_name in list(sys.modules):
        if mod_name == "azmy.backbone_real.learning" or mod_name.startswith(
            blocked_prefixes
        ):
            monkeypatch.delitem(sys.modules, mod_name, raising=False)

    real_import = builtins.__import__

    def _blocked_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "azmy.backbone_real.learning" or name.startswith(blocked_prefixes):
            raise ImportError(f"blocked {name}")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr(builtins, "__import__", _blocked_import)

    adapter_fallback = LearningAdapter(allow_fallback=True)
    status = adapter_fallback.status()
    assert status.available is False
    assert status.mode == "fallback"

    adapter_strict = LearningAdapter(allow_fallback=False)
    with pytest.raises(LearningUnavailableError):
        adapter_strict.status()
