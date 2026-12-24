import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from azmy.cores import (
    AuditCore,
    BrainCore,
    CodeCore,
    DomainCore,
    SecurityError,
    VisionCore,
)


def test_brain_core():
    brain = BrainCore()
    r = brain.reason("تحليل حالة مريض في العناية المركزة")
    assert r["confidence"] > 0.5
    assert any("\u0600" <= c <= "\u06ff" for c in r["reasoning"])
    print(f"   🧠 BrainCore: backbone_linked={r['backbone_linked']}")


def test_vision_core_safe():
    v = VisionCore()
    r = v.analyze_image("test.jpg")
    assert r["safety_check"] is True
    print(f"   👁️ VisionCore: backbone_linked={r['backbone_linked']}")


def test_vision_core_blocks_malicious():
    v = VisionCore()
    try:
        v.analyze_image("malware.exe")
        assert False, "يجب أن يرفض .exe"
    except SecurityError as e:
        assert "not allowed" in str(e)


def test_code_core():
    c = CodeCore()
    code = c.generate_code("دالة تحسب المضروب")
    assert "def" in code
    analysis = c.analyze_code(code)
    assert "complexity" in analysis
    print(f"   💻 CodeCore: backbone_linked={analysis['backbone_linked']}")


def test_audit_core():
    a = AuditCore()
    assert a.validate_output({"x": 1}) is True
    h = a.detect_hallucination("نص عربي متسق")
    assert h["is_hallucination"] is False
    print(f"   🔍 AuditCore: backbone_linked={h['backbone_linked']}")


def test_all_five_cores_exist():
    cores = [BrainCore(), VisionCore(), CodeCore(), AuditCore(), DomainCore()]
    assert len(cores) == 5
    print("   ✅ النوى الخمس كلها موجودة")
