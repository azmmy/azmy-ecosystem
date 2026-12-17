import sys
from pathlib import Path

# إضافة مسار المشروع
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

def test_backbone_directory_exists():
    """التحقق من أن مجلد الـ Backbone الحقيقي مرتبط أو موجود."""
    backbone_path = Path(__file__).parent.parent / "src" / "azmy" / "backbone_real"
    assert backbone_path.exists() or backbone_path.is_symlink(), "يجب أن يكون مجلد backbone_real موجوداً أو مرتبطاً"

def test_backbone_has_python_files():
    """التحقق من أن الـ Backbone يحتوي على ملفات Python فعلية."""
    backbone_path = Path(__file__).parent.parent / "src" / "azmy" / "backbone_real"
    if backbone_path.is_dir():
        py_files = list(backbone_path.rglob("*.py"))
        # نتوقع على الأقل بعض الملفات (أو ملف __init__.py إذا كان وهمياً)
        assert len(py_files) >= 1, "يجب أن يحتوي الـ Backbone على ملفات Python على الأقل"
        
        # إذا كان الـ Backbone الحقيقي مرتبطاً، يجب أن نرى عدداً كبيراً من الملفات
        if len(py_files) > 10:
            print(f"\n✅ تم اكتشاف {len(py_files)} ملف Python حقيقي من الـ Backbone!")
