"""Dry-run validation tests for Orchestrator."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
import pytest
from azmy import BACKBONE_AVAILABLE
from azmy.orchestrator import Orchestrator

pytestmark = pytest.mark.skipif(not BACKBONE_AVAILABLE, reason="Backbone not available")


class TestDryRunValidation:
    def test_validation_passes_for_langgraph(self, tmp_path):
        orch = Orchestrator()
        result = orch.process(
            goal="تحليل أشعة صدر", compiler="langgraph", output_dir=str(tmp_path)
        )
        assert result.success is True
        assert result.validation_passed is True
        assert result.validation_report["ast_valid"] is True
        assert result.validation_report["files_checked"] >= 1

    def test_validation_detects_syntax_error(self, tmp_path):
        orch = Orchestrator()
        p = tmp_path / "broken.py"
        # الـ \n هنا تبقى escape sequence -> تُكتب كـ newlines حقيقية في الملف المكسور
        p.write_text("def broken(:\n    pass\n", encoding="utf-8")
        report = orch._validate_generated_code([str(p)])
        assert report["ast_valid"] is False
        assert len(report["errors"]) >= 1

    def test_validation_skips_missing_file(self, tmp_path):
        orch = Orchestrator()
        report = orch._validate_generated_code([str(tmp_path / "nope.py")])
        assert report["files_checked"] == 0
        assert len(report["errors"]) == 1
