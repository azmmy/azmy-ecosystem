"""Text dashboard (Wave 70) - stdlib only, lazy exports."""
import importlib

_EXPORTS = {"render_dashboard": "dashboard", "render_events": "dashboard",
            "watch": "dashboard"}
__all__ = sorted(_EXPORTS)
__version__ = "1.0.0"


def __getattr__(name):
    if name in _EXPORTS:
        mod = importlib.import_module(f".{_EXPORTS[name]}", __name__)
        return getattr(mod, name)
    raise AttributeError(name)
