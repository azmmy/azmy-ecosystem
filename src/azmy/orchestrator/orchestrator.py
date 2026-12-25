"""المنسق الرئيسي — ذكي بتحليل الهدف."""

import time
from pathlib import Path
from typing import Any, ClassVar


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

    DOMAIN_KEYWORDS: ClassVar[dict] = {
        "medical": ["أشعة", "مريض", "طبي", "تشخيص", "علاج", "صحة"],
        "legal": ["عقد", "قانون", "قضية", "محامي", "محكمة"],
        "content": ["سكريبت", "فيديو", "ريلز", "محتوى", "منشور"],
        "education": ["تعليم", "منهج", "درس", "طالب"],
        "financial": ["مالي", "استثمار", "محفظة", "سوق", "مبيعات", "بيانات"],
        "technical": ["كود", "برمجة", "تطبيق", "نظام"],
    }

    DOMAIN_SPECIALIST: ClassVar[dict] = {
        "medical": "radiologist",
        "legal": "legal_researcher",
        "content": "content_writer",
        "education": "curriculum_designer",
        "financial": "financial_analyst",
        "technical": "software_architect",
        "general": "specialist",
    }

    def __init__(
        self,
        provider: str = "gemini",
        api_key: str | None = None,
        workflow_adapter: Any | None = None,
        kernels_adapter: Any | None = None,
    ):
        self.provider = provider
        self.api_key = api_key
        self.workflow_adapter = workflow_adapter
        self.kernels_adapter = kernels_adapter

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

    def _resolve_workflow_adapter(self) -> Any | None:
        if self.workflow_adapter is not None:
            return self.workflow_adapter
        try:
            from azmy.workflow import BackboneWorkflowAdapter

            return BackboneWorkflowAdapter()
        except ImportError:
            return None
        except (
            AttributeError,
            RuntimeError,
            ValueError,
            TypeError,
            KeyError,
            OSError,
        ) as exc:
            import logging

            logging.getLogger(__name__).warning("workflow_adapter init failed: %s", exc)
            return None

    def _resolve_kernels_adapter(self) -> Any | None:
        if self.kernels_adapter is not None:
            return self.kernels_adapter
        try:
            from azmy.kernels import BackboneKernelsAdapter

            return BackboneKernelsAdapter()
        except ImportError:
            return None
        except (
            AttributeError,
            RuntimeError,
            ValueError,
            TypeError,
            KeyError,
            OSError,
        ) as exc:
            import logging

            logging.getLogger(__name__).warning("kernels_adapter init failed: %s", exc)
            return None

    def inspect_code_workflow(
        self,
        code: str,
        source: str = "<orchestrator>",
        language: str = "python",
        adapter: Any | None = None,
    ) -> dict[str, Any] | None:
        wf = adapter or self._resolve_workflow_adapter()
        if wf is None:
            return None
        scan = wf.scan_secrets(code, source=source)
        refined = wf.refine_code(code, language=language)
        return {"scan": scan, "refined": refined}

    def check_kernels_status(
        self,
        adapter: Any | None = None,
    ) -> dict[str, Any] | None:
        kernels = adapter or self._resolve_kernels_adapter()
        if kernels is None:
            return None
        status: dict[str, Any] = {
            "audit": kernels.audit_status(),
            "brain": kernels.brain_status(),
        }
        for name in ("vision", "code", "domain"):
            fn = getattr(kernels, f"{name}_status", None)
            if callable(fn):
                status[name] = fn()
        return status

    def _build_validation_report(
        self,
        base_report: dict | None,
        *,
        goal: str,
        inspect_workflow: bool,
        workflow_source: str,
        workflow_language: str,
    ) -> dict:
        report = dict(base_report) if isinstance(base_report, dict) else {}
        if inspect_workflow:
            report["workflow_inspection"] = self.inspect_code_workflow(
                code=goal,
                source=workflow_source,
                language=workflow_language,
            )
        return report

    @staticmethod
    def _has_workflow_findings(report: dict | None) -> bool:
        if not isinstance(report, dict):
            return False
        wf = report.get("workflow_inspection")
        if not isinstance(wf, dict):
            return False
        scan = wf.get("scan")
        if not isinstance(scan, dict):
            return False
        findings = scan.get("findings")
        return bool(findings)

    def _resolve_validation_passed(
        self,
        base_passed: bool,
        report: dict | None,
        *,
        fail_on_workflow_secrets: bool,
    ) -> bool:
        if fail_on_workflow_secrets and self._has_workflow_findings(report):
            return False
        return bool(base_passed)

    def process(
        self,
        goal: str,
        compiler: str = "langgraph",
        output_dir: str | None = None,
        pattern: str = "router",
        inspect_workflow: bool = False,
        workflow_source: str = "<orchestrator>",
        workflow_language: str = "python",
        fail_on_workflow_secrets: bool = False,
        **kwargs,
    ) -> OrchestratorResult:
        start = time.time()
        reg_error: str | None = None
        try:
            try:
                from azmy.backbone_real.compilers import REGISTRY
            except ImportError as _reg_exc:
                REGISTRY = {}
                reg_error = str(_reg_exc)
        except (
            AttributeError,
            RuntimeError,
            ValueError,
            TypeError,
            KeyError,
            OSError,
        ) as e:
            import logging

            logging.getLogger(__name__).warning("REGISTRY load failed: %s", e)
            return OrchestratorResult(
                success=False,
                output=f"فشل: {e}",
                latency_ms=(time.time() - start) * 1000,
                agents=[],
                validation_report=self._build_validation_report(
                    None,
                    goal=goal,
                    inspect_workflow=inspect_workflow,
                    workflow_source=workflow_source,
                    workflow_language=workflow_language,
                ),
            )
        if compiler not in REGISTRY:
            _msg = f"المترجم {compiler} غير متاح."
            if reg_error:
                _msg += f" (backbone_real.compilers unavailable: {reg_error})"
            return OrchestratorResult(
                success=False,
                output=_msg,
                latency_ms=(time.time() - start) * 1000,
                agents=[],
                validation_report=self._build_validation_report(
                    None,
                    goal=goal,
                    inspect_workflow=inspect_workflow,
                    workflow_source=workflow_source,
                    workflow_language=workflow_language,
                ),
            )
        contract = self._build_contract(goal, pattern=pattern)
        if output_dir is None:
            output_dir = str(Path.home() / "azmy-ecosystem" / "output")
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        try:
            plugin = REGISTRY[compiler]
            generated = plugin.compile(contract, output_dir)
            validation = self._validate_generated_code(generated)
            agents_list = [a["role_id"] for a in contract["agents"]]
            _validation_report = self._build_validation_report(
                validation,
                goal=goal,
                inspect_workflow=inspect_workflow,
                workflow_source=workflow_source,
                workflow_language=workflow_language,
            )
            return OrchestratorResult(
                success=True,
                output=f"✅ تم التوليد بنجاح عبر {compiler}. الملفات: {len(generated)} ملف/ملفات",
                latency_ms=(time.time() - start) * 1000,
                agents=agents_list,
                generated_files=list(generated) if generated else [],
                compiler_used=compiler,
                domain=contract["project_metadata"]["domain"],
                validation_passed=self._resolve_validation_passed(
                    validation["ast_valid"],
                    _validation_report,
                    fail_on_workflow_secrets=fail_on_workflow_secrets,
                ),
                validation_report=_validation_report,
            )
        except (
            AttributeError,
            RuntimeError,
            ValueError,
            TypeError,
            KeyError,
            OSError,
        ) as e:
            import logging

            logging.getLogger(__name__).warning(
                "compile failed for %s: %s", compiler, e
            )
            return OrchestratorResult(
                success=False,
                output=f"فشل: {e}",
                latency_ms=(time.time() - start) * 1000,
                agents=[],
                compiler_used=compiler,
                validation_report=self._build_validation_report(
                    None,
                    goal=goal,
                    inspect_workflow=inspect_workflow,
                    workflow_source=workflow_source,
                    workflow_language=workflow_language,
                ),
            )
