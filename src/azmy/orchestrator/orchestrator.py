"""المنسق الرئيسي لمنظومة عزمي — واجهة التشغيل لـ Backbone."""
import time
from pathlib import Path
from typing import List, Optional


class OrchestratorResult:
    def __init__(
        self,
        success: bool,
        output: str,
        latency_ms: float,
        agents: List[str],
        generated_files: Optional[List[str]] = None,
        compiler_used: Optional[str] = None,
    ):
        self.success = success
        self.output = output
        self.latency_ms = latency_ms
        self.agents = agents
        self.generated_files = generated_files or []
        self.compiler_used = compiler_used


class Orchestrator:
    """واجهة التشغيل لمنظومة عزمي — تستدعي Backbone الحقيقي.

    AZMY = واجهة تشغيل.
    Backbone = المحرك (المترجمات).
    """

    def __init__(self, provider: str = "gemini", api_key: Optional[str] = None):
        self.provider = provider
        self.api_key = api_key

    def _build_contract(self, goal: str, pattern: str = "router") -> dict:
        """بناء عقد بصيغة Backbone من الهدف العربي."""
        return {
            "project_metadata": {
                "name": "azmy_orchestrator_project",
                "selected_pattern": pattern,
            },
            "agents": [
                {"role_id": "router", "in_scope": [goal], "out_of_scope": ["الرد المباشر"]},
                {"role_id": "specialist", "in_scope": ["تنفيذ المهمة المتخصصة"], "out_of_scope": ["التوجيه"]},
                {"role_id": "reviewer", "in_scope": ["مراجعة المخرجات"], "out_of_scope": ["التنفيذ"]},
            ],
            "artifact_flow": [
                {"from": "router", "to": "specialist"},
                {"from": "specialist", "to": "reviewer"},
            ],
        }

    def process(
        self,
        goal: str,
        compiler: str = "langgraph",
        output_dir: Optional[str] = None,
        pattern: str = "router",
        **kwargs,
    ) -> OrchestratorResult:
        """معالجة الهدف عبر استدعاء Backbone الحقيقي."""
        start = time.time()

        # 1. استدعاء REGISTRY من Backbone
        try:
            from azmy.backbone_real.compilers import REGISTRY
        except Exception as e:
            return OrchestratorResult(
                success=False,
                output=f"فشل الاتصال بـ Backbone: {e}",
                latency_ms=(time.time() - start) * 1000,
                agents=[],
            )

        if compiler not in REGISTRY:
            return OrchestratorResult(
                success=False,
                output=f"المترجم '{compiler}' غير متاح. المتاح: {list(REGISTRY.keys())}",
                latency_ms=(time.time() - start) * 1000,
                agents=[],
            )

        # 2. بناء العقد
        contract = self._build_contract(goal, pattern=pattern)

        # 3. مجلد الإخراج
        if output_dir is None:
            output_dir = str(Path.home() / "azmy-ecosystem" / "output")
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        # 4. استدعاء المترجم الحقيقي
        try:
            plugin = REGISTRY[compiler]
            generated = plugin.compile(contract, output_dir)
            agents_list = [a["role_id"] for a in contract["agents"]]

            return OrchestratorResult(
                success=True,
                output=f"✅ تم التوليد بنجاح عبر {compiler}.\nالملفات: {generated}",
                latency_ms=(time.time() - start) * 1000,
                agents=agents_list,
                generated_files=list(generated) if generated else [],
                compiler_used=compiler,
            )
        except Exception as e:
            return OrchestratorResult(
                success=False,
                output=f"فشل التوليد: {type(e).__name__}: {e}",
                latency_ms=(time.time() - start) * 1000,
                agents=[],
                compiler_used=compiler,
            )
