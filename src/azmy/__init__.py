"""AZMY Ecosystem — الواجهة التفاعلية لمنظومة عزمي."""

from importlib.metadata import PackageNotFoundError as _PNE
from importlib.metadata import version as _pkg_version

# الإصدار الديناميكي: يقرأ من الحزمة المثبتة (pyproject.toml = الحقيقة)
try:
    __version__ = _pkg_version("azmy-ecosystem")
except _PNE:
    __version__ = "0.0.0.dev"

# ربط الـ Backbone عند توفره (عزل كامل)
try:
    from . import backbone_real as backbone

    BACKBONE_AVAILABLE = True
except (ImportError, AttributeError, RuntimeError, OSError):
    backbone = None
    BACKBONE_AVAILABLE = False
