import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from azmy.adapters import (
    VisionAgentAdapter,
    CodeAgentAdapter,
    AuditReleaseAgentAdapter,
    AudioAgentAdapter,
)


def test_vision_agent_real():
    """اختبار VisionAgent الحقيقي من Backbone."""
    agent = VisionAgentAdapter()
    result = agent.process("test_image.jpg", task="analyze")

    assert result is not None
    assert "backbone_linked" in result
    print(f"\n👁️ VisionAgent: backbone_linked={result['backbone_linked']}")
    if result.get("backbone_linked"):
        print(f"   ✅ يستورد فعلياً من backbone_real.agents.specialists.vision_agent")


def test_code_agent_real():
    """اختبار CodeAgent الحقيقي من Backbone."""
    agent = CodeAgentAdapter()
    result = agent.process("def hello(): pass", task="analyze")

    assert result is not None
    assert "backbone_linked" in result
    print(f"\n💻 CodeAgent: backbone_linked={result['backbone_linked']}")
    if result.get("backbone_linked"):
        print(f"   ✅ يستورد فعلياً من backbone_real.agents.specialists.code_agent")


def test_audit_release_agent_real():
    """اختبار AuditReleaseAgent الحقيقي من Backbone."""
    agent = AuditReleaseAgentAdapter()
    result = agent.process("test_project", task="audit")

    assert result is not None
    assert "backbone_linked" in result
    print(f"\n🔍 AuditReleaseAgent: backbone_linked={result['backbone_linked']}")
    if result.get("backbone_linked"):
        print(
            f"   ✅ يستورد فعلياً من backbone_real.agents.specialists.audit_release_agent"
        )
        print(f"   ✅ run() تم توحيدة إلى process()")


def test_all_three_agents_unified_interface():
    """اختبار أن جميع الوكلاء تستخدم process() الموحدة."""
    agents = [VisionAgentAdapter(), CodeAgentAdapter(), AuditReleaseAgentAdapter()]

    for agent in agents:
        assert hasattr(
            agent, "process"
        ), f"{agent.__class__.__name__} يجب أن تحتوي على process()"
        assert callable(agent.process), f"process() يجب أن تكون callable"

    print(f"\n✅ جميع الوكلاء الـ 3 تستخدم واجهة process() الموحدة")


def test_audio_agent_real():
    """اختبار AudioAgent الحقيقي من Backbone."""
    agent = AudioAgentAdapter()
    result = agent.process("test_audio.wav", task="analyze")

    assert result is not None
    assert "backbone_linked" in result
    print(f"\n🎧 AudioAgent: backbone_linked={result['backbone_linked']}")
    if result.get("backbone_linked"):
        print("   ✅ يستورد فعلياً من backbone_real.agents.specialists.audio_agent")
