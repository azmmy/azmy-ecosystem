import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from azmy.adapters.content_creator import VideoScriptStudioAgent

def test_process_method_exists():
    agent = VideoScriptStudioAgent()
    assert hasattr(agent, 'process'), "يجب أن تحتوي على process()"
    assert callable(agent.process), "process() يجب أن تكون callable"

def test_process_execution():
    agent = VideoScriptStudioAgent()
    result = agent.process(topic="مستقبل الذكاء الاصطناعي", tone="حماسي", duration="60s")
    assert result.success == True
    assert "مستقبل الذكاء الاصطناعي" in result.content
    assert result.metadata["topic"] == "مستقبل الذكاء الاصطناعي"

def test_backward_compatibility():
    agent = VideoScriptStudioAgent()
    import warnings
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        result = agent.run(topic="اختبار التوافق", duration="30s")
        assert len(w) == 1
        assert issubclass(w[-1].category, DeprecationWarning)
        assert result.success == True
