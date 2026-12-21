import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import pytest

from azmy import BACKBONE_AVAILABLE
from azmy.orchestrator import Orchestrator

pytestmark = pytest.mark.skipif(
    not BACKBONE_AVAILABLE, reason="Backbone not available (needs local symlink)"
)


def test_orchestrator_real_e2e():
    """اختبار end-to-end حقيقي للمنسق (Backbone compilers)."""
    orch = Orchestrator(provider="gemini")
    result = orch.process(goal="تحليل أشعة صدر")

    assert result.success is True
    assert "router" in result.agents
    assert result.latency_ms < 3000, "زمن الاستجابة يجب أن يكون أقل من 3 ثوانٍ"
    assert any(
        "\u0600" <= c <= "\u06ff" for c in result.output
    ), "المخرج يجب أن يحتوي على نص عربي"
