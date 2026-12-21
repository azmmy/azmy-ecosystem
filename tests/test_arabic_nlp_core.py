import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from azmy.cores import DomainCore


def test_domain_core_arabic_understanding():
    """اختبار فهم النواة للمجال والسياق العربي."""
    domain = DomainCore(domain="medical")
    result = domain.understand_context(
        "المريض يحتاج إلى مراجعة الطبيب للأشعة", domain="medical"
    )

    assert result["context"] == "سياق medical"
    assert "raw_text" in result
    assert len(result["raw_text"]) > 0
