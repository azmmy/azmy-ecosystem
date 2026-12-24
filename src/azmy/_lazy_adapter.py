from __future__ import annotations

import importlib
import sys
from collections.abc import Callable
from typing import Any, TypeVar

T = TypeVar("T")


class LazyAdapterError(RuntimeError):
    pass


def load_backbone_symbol(
    module_path: str,
    symbol_name: str,
    *,
    error_cls: type[Exception] = LazyAdapterError,
    instantiate: bool = True,
    factory: Callable[[Any], T] | None = None,
) -> Any:
    try:
        mod = sys.modules.get(module_path)
        if mod is None:
            mod = importlib.import_module(module_path)
    except Exception as exc:
        raise error_cls(f"{module_path} unavailable") from exc

    symbol = getattr(mod, symbol_name, None)
    if symbol is None:
        raise error_cls(f"{symbol_name} missing")

    if factory is not None:
        try:
            return factory(symbol)
        except error_cls:
            raise
        except Exception as exc:
            raise error_cls(f"{symbol_name} initialization failed") from exc

    if not instantiate:
        return symbol

    try:
        return symbol()
    except Exception as exc:
        raise error_cls(f"{symbol_name} initialization failed") from exc
