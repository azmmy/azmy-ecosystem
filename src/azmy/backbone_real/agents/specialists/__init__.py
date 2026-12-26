"""الوكلاء المختصون للمرحلة 5 داخل حزم الباترنز."""
from importlib import import_module
from typing import Any

_LAZY_EXPORTS: dict[str, tuple[str, str]] = {
    "VideoAgent": (".video_agent", "VideoAgent"),
    "AudioAgent": (".audio_agent", "AudioAgent"),
    "VisionAgent": (".vision_agent", "VisionAgent"),
    "PDFAgent": (".pdf_agent", "PDFAgent"),
}

__all__ = list(_LAZY_EXPORTS.keys())

def __getattr__(name: str) -> Any:
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = import_module(target[0], __package__)
    value = getattr(module, target[1])
    globals()[name] = value
    return value
