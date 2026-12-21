"""Integration tests — End-to-End pipeline for AZMY Ecosystem.

Tests full flow: Arabic goal → Orchestrator → Backbone Compiler → Generated Code.
"""

import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

import pytest

from azmy import BACKBONE_AVAILABLE
from azmy.orchestrator import Orchestrator

# skip كل الاختبارات في هذا الملف إذا لم يكن Backbone متاحاً
pytestmark = pytest.mark.skipif(
    not BACKBONE_AVAILABLE, reason="Backbone not available (needs local symlink)"
)


class TestCompilersE2E:
    """One test per compiler — verify full end-to-end."""

    def test_langgraph_medical_e2e(self, tmp_path):
        """Medical goal → LangGraph compiler → valid Python."""
        orch = Orchestrator()
        result = orch.process(
            goal="تحليل أشعة صدر لمريض", compiler="langgraph", output_dir=str(tmp_path)
        )
        assert result.success is True
        assert result.compiler_used == "langgraph"
        assert len(result.generated_files) == 1
        assert Path(result.generated_files[0]).suffix == ".py"

    def test_pydantic_ai_legal_e2e(self, tmp_path):
        """Legal goal → Pydantic AI compiler."""
        orch = Orchestrator()
        result = orch.process(
            goal="مراجعة عقد إيجار تجاري",
            compiler="pydantic_ai",
            output_dir=str(tmp_path),
        )
        assert result.success is True
        assert result.compiler_used == "pydantic_ai"
        assert len(result.generated_files) == 1

    def test_crewai_content_e2e(self, tmp_path):
        """Content creation goal → CrewAI compiler."""
        orch = Orchestrator()
        result = orch.process(
            goal="توليد سكريبت فيديو ريلز", compiler="crewai", output_dir=str(tmp_path)
        )
        assert result.success is True
        assert result.compiler_used == "crewai"
        assert len(result.generated_files) == 1

    def test_autogen_education_e2e(self, tmp_path):
        """Education goal → AutoGen compiler."""
        orch = Orchestrator()
        result = orch.process(
            goal="بناء منهج تعليمي للرياضيات",
            compiler="autogen",
            output_dir=str(tmp_path),
        )
        assert result.success is True
        assert result.compiler_used == "autogen"
        assert len(result.generated_files) == 1

    def test_edge_financial_e2e(self, tmp_path):
        """Financial goal → Edge compiler."""
        orch = Orchestrator()
        result = orch.process(
            goal="تحليل استثماري لمحفظة أسهم", compiler="edge", output_dir=str(tmp_path)
        )
        assert result.success is True
        assert result.compiler_used == "edge"
        assert len(result.generated_files) == 1

    def test_llamaindex_research_e2e(self, tmp_path):
        """Research goal → LlamaIndex compiler."""
        orch = Orchestrator()
        result = orch.process(
            goal="بحث في قواعد المعرفة", compiler="llamaindex", output_dir=str(tmp_path)
        )
        assert result.success is True
        assert result.compiler_used == "llamaindex"
        assert len(result.generated_files) == 1

    def test_smolagents_general_e2e(self, tmp_path):
        """General goal → SmolAgents compiler."""
        orch = Orchestrator()
        result = orch.process(
            goal="مهمة عامة", compiler="smolagents", output_dir=str(tmp_path)
        )
        assert result.success is True
        assert result.compiler_used == "smolagents"
        assert len(result.generated_files) == 1


class TestAllCompilersE2E:
    """Test all 7 compilers in one run."""

    def test_all_registered_compilers_work(self, tmp_path):
        """All registered compilers work with default pattern."""
        from azmy.backbone_real.compilers import REGISTRY

        orch = Orchestrator()
        results = {}
        for compiler_name in REGISTRY.keys():
            sub_dir = tmp_path / compiler_name
            sub_dir.mkdir()
            result = orch.process(
                goal="تحليل أشعة صدر",
                compiler=compiler_name,
                output_dir=str(sub_dir),
            )
            results[compiler_name] = {
                "success": result.success,
                "files": len(result.generated_files),
            }

        assert len(results) == len(REGISTRY)
        for name, info in results.items():
            assert info["success"] is True, f"{name} failed"
            assert info["files"] >= 1, f"{name} produced no files"


class TestErrorHandlingE2E:
    """Graceful failure scenarios."""

    def test_invalid_compiler_fails_gracefully(self):
        """Unknown compiler fails with clear error, no exception."""
        orch = Orchestrator()
        result = orch.process(goal="تحليل أشعة صدر", compiler="nonexistent_compiler")
        assert result.success is False
        assert "غير متاح" in result.output
        assert result.generated_files == []


class TestGeneratedCodeQuality:
    """Validate the quality of generated code."""

    def test_generated_code_is_valid_python(self, tmp_path):
        """Generated code parses as valid Python (ast.parse)."""
        orch = Orchestrator()
        result = orch.process(
            goal="تحليل أشعة صدر",
            compiler="langgraph",
            output_dir=str(tmp_path),
        )
        assert result.success is True
        code_file = Path(result.generated_files[0])
        assert code_file.exists()
        content = code_file.read_text(encoding="utf-8")
        ast.parse(content)  # Raises SyntaxError if invalid
        assert len(content) > 100  # Non-trivial
