
# محاولة استيراد الـ Backbone الحقيقي إذا كان مرتبطاً
try:
    from . import backbone_real as backbone
    BACKBONE_AVAILABLE = True
except ImportError:
    BACKBONE_AVAILABLE = False
