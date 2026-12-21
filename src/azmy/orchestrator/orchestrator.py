"""المنسق الرئيسي — ذكي بتحليل الهدف."""

import time
from pathlib import Path
from typing import List, Optional


class OrchestratorResult:
    def __init__(
        self,
        success,
        output,
        latency_ms,
        agents,
        generated_files=None,
        compiler_used=None,
        domain=None,
        validation_passed=True,
        validation_report=None,
    ):
        self.success = success
        self.output = output
        self.latency_ms = latency_ms
        self.agents = agents
        self.generated_files = generated_files or []
        self.compiler_used = compiler_used
        self.domain = domain
        self.validation_passed = validation_passed
        self.validation_report = validation_report or {}


class Orchestrator:
    """واجهة التشغيل — ذكية بتحليل الهدف."""

    DOMAIN_KEYWORDS = {
        "medical": ["أشعة", "مريض", "طبي", "تشخيص", "علاج", "صحة"],
        "legal": ["عقد", "قانون", "قضية", "محامي", "محكمة"],
        "content": ["سكريبت", "فيديو", "ريلز", "محتوى", "منشور"],
        "education": ["تعليم", "منهج", "درس", "طالب"],
        "financial": ["مالي", "استثمار", "محفظة", "سوق", "مبيعات", "بيانات"],
        "technical": ["كود", "برمجة", "تطبيق", "نظام"],
    }

    DOMAIN_SPECIALIST = {
        "medical": "radiologist",
        "legal": "legal_researcher",
        "content": "content_writer",
        "education": "curriculum_designer",
        "financial": "financial_analyst",
        "technical": "software_architect",
        "general": "specialist",
    }

    def __init__(self, provider: str = "gemini", api_key: Optional[str] = None):
        self.provider = provider
        self.api_key = api_key

    def _detect_domain(self, goal: str) -> str:
        best, best_score = "general", 0
        for domain, kws in self.DOMAIN_KEYWORDS.items():
            score = sum(1 for kw in kws if kw in goal)
            if score > best_score:
                best, best_score = domain, score
        return best

    def _build_contract(self, goal: str, pattern: str = "router") -> dict:
        domain = self._detect_domain(goal)
        specialist = self.DOMAIN_SPECIALIST.get(domain, "specialist")
        return {
            "project_metadata": {
                "name": f"azmy_{domain}_project",
                "selected_pattern": pattern,
                "domain": domain,
            },
            "agents": [
                {
                    "role_id": "router",
                    "in_scope": [goal],
                    "out_of_scope": ["الرد المباشر"],
                },
                {
                    "role_id": specialist,
                    "in_scope": [f"تنفيذ ({domain})"],
                    "out_of_scope": ["التوجيه"],
                },
                {
                    "role_id": "reviewer",
                    "in_scope": ["مراجعة"],
                    "out_of_scope": ["التنفيذ"],
                },
            ],
            "artifact_flow": [
                {"from": "router", "to": specialist},
                {"from": specialist, "to": "reviewer"},
            ],
        }

    def _validate_generated_code(self, files):
        """Dry-run validation: AST + import availability."""
        import ast as _ast
        import importlib.util as _il

        report = {
            "ast_valid": True,
            "imports_ok": True,
            "files_checked": 0,
            "errors": [],
            "warnings": [],
        }
        for f in files or []:
            pf = Path(f)
            if not pf.exists():
                report["errors"].append(f"missing: {pf.name}")
                continue
            report["files_checked"] += 1
            try:
                tree = _ast.parse(pf.read_text(encoding="utf-8"))
            except SyntaxError as e:
                report["ast_valid"] = False
                report["errors"].append(f"SyntaxError: {e}")
                continue
            for node in _ast.walk(tree):
                if isinstance(node, _ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        try:
                            if _il.find_spec(top) is None:
                                report["imports_ok"] = False
                                report["warnings"].append(f"missing import: {top}")
                        except (ImportError, ValueError):
                            report["warnings"].append(f"import error: {top}")
                elif isinstance(node, _ast.ImportFrom) and node.module:
                    top = node.module.split(".")[0]
                    try:
                        if _il.find_spec(top) is None:
                            report["imports_ok"] = False
                            report["warnings"].append(f"missing import: {top}")
                    except (ImportError, ValueError):
                        report["warnings"].append(f"import error: {top}")
        return report

    def _validate_generated_code(self, files):
        """Dry-run validation: AST + import availability."""
        import ast as _ast
        import importlib.util as _il

        report = {
            "ast_valid": True,
            "imports_ok": True,
            "files_checked": 0,
            "errors": [],
            "warnings": [],
        }
        for f in files or []:
            pf = Path(f)
            if not pf.exists():
                report["errors"].append(f"missing: {pf.name}")
                continue
            report["files_checked"] += 1
            try:
                tree = _ast.parse(pf.read_text(encoding="utf-8"))
            except SyntaxError as e:
                report["ast_valid"] = False
                report["errors"].append(f"SyntaxError: {e}")
                continue
            for node in _ast.walk(tree):
                if isinstance(node, _ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        try:
                            if _il.find_spec(top) is None:
                                report["imports_ok"] = False
                                report["warnings"].append(f"missing import: {top}")
                        except (ImportError, ValueError):
                            report["warnings"].append(f"import error: {top}")
                elif isinstance(node, _ast.ImportFrom) and node.module:
                    top = node.module.split(".")[0]
                    try:
                        if _il.find_spec(top) is None:
                            report["imports_ok"] = False
                            report["warnings"].append(f"missing import: {top}")
                    except (ImportError, ValueError):
                        report["warnings"].append(f"import error: {top}")
        return report

    def process(
        self,
        goal: str,
        compiler: str = "langgraph",
        output_dir: Optional[str] = None,
        pattern: str = "router",
        **kwargs,
    ) -> OrchestratorResult:
        start = time.time()
        try:
            try:
                from azmy.backbone_real.compilers import REGISTRY
            except ImportError:
                REGISTRY = {}
        except Exception as e:
            return OrchestratorResult(
                success=False,
                output=f"فشل: {e}",
                latency_ms=(time.time() - start) * 1000,
                agents=[],
            )
        if compiler not in REGISTRY:
            return OrchestratorResult(
                success=False,
                output=f"المترجم {compiler} غير متاح.",
                latency_ms=(time.time() - start) * 1000,
                agents=[],
            )
        contract = self._build_contract(goal, pattern=pattern)
        if output_dir is None:
            output_dir = str(Path.home() / "azmy-ecosystem" / "output")
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        try:
            plugin = REGISTRY[compiler]
            generated = plugin.compile(contract, output_dir)
            validation = self._validate_generated_code(generated)
            validation = self._validate_generated_code(generated)
            agents_list = [a["role_id"] for a in contract["agents"]]
            return OrchestratorResult(
                success=True,
                output=f"✅ تم التوليد بنجاح عبر {compiler}. الملفات: {len(generated)} ملف/ملفات",
                latency_ms=(time.time() - start) * 1000,
                agents=agents_list,
                generated_files=list(generated) if generated else [],
                compiler_used=compiler,
                domain=contract["project_metadata"]["domain"],
                validation_passed=validation["ast_valid"],
                validation_report=validation,
            )
        except Exception as e:
            return OrchestratorResult(
                success=False,
                output=f"فشل: {e}",
                latency_ms=(time.time() - start) * 1000,
                agents=[],
                compiler_used=compiler,
            )
