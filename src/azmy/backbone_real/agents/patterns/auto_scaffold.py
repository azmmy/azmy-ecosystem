"""توليد وتسجيل الباترن والوكيل المختص تلقائياً بنفس بنية النظام."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Optional, Tuple
from .specialist_ref import SpecialistRef

from ..base import BaseAgent
try:
    from .pattern_registry import PatternRegistry
except ImportError:
    from .registry import PatternRegistry

try:
    from .pattern_spec import PatternSpec
except ImportError:
    try:
        from .pattern_registry import PatternSpec
    except ImportError:
        from .registry import PatternSpec


def _normalize_slug(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_]+", "_", name.strip().lower())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned or "custom"


def _to_class_prefix(slug: str) -> str:
    base = slug[:-8] if slug.endswith("_pattern") else slug
    parts = [p.capitalize() for p in base.split("_") if p]
    return "".join(parts) or "Auto"


def build_auto_specialist_class(class_name: str, input_type: str, default_task: str) -> type[BaseAgent]:
    """ينشئ صنف وكيل مختص يرث من BaseAgent ديناميكياً بنفس سلوك الوكلاء المختصين."""

    def __init__(self, name: str = class_name) -> None:
        BaseAgent.__init__(self, name=name)

    def process(self, payload: Any, task: str = default_task) -> Dict[str, Any]:
        self.add_step(f"process_{input_type}", f"Running task='{task}' on {input_type} payload")
        content = payload if isinstance(payload, str) else str(payload)
        lines_count = len(content.splitlines()) if content else 0
        summary = f"{self.name} processed {lines_count} line(s) for task '{task}'"
        self.make_decision(f"{input_type}_processed", summary, confidence=1.0, lines_count=lines_count)
        return {
            "agent": self.name,
            "input_type": input_type,
            "task": task,
            "lines_count": lines_count,
            "summary": summary,
        }

    return type(
        class_name,
        (BaseAgent,),
        {
            "__doc__": f"وكيل مختص مولّد تلقائياً لمعالجة مدخلات '{input_type}'.",
            "__init__": __init__,
            "process": process,
        },
    )


def write_specialist_module(project_dir: Path, slug: str, class_name: str, input_type: str, default_task: str) -> Path:
    """يكتب ملف الوكيل المختص على القرص بنفس بنية src/backbone_agents/agents/specialists."""
    specialists_dir = project_dir / "src" / "backbone_agents" / "agents" / "specialists"
    specialists_dir.mkdir(parents=True, exist_ok=True)
    target = specialists_dir / f"{slug}_agent.py"
    code = f'''"""{class_name} — وكيل مختص مولّد تلقائياً ضمن نطاق باترن {input_type}."""
from __future__ import annotations

from typing import Any, Dict

from ..base import BaseAgent


class {class_name}(BaseAgent):
    """ينفّذ مهام التحليل أو المعالجة على مدخلات '{input_type}'."""

    def __init__(self, name: str = "{class_name}") -> None:
        super().__init__(name=name)

    def process(self, payload: Any, task: str = "{default_task}") -> Dict[str, Any]:
        self.add_step("process_{input_type}", f"Running task='{{task}}' on {input_type} payload")
        content = payload if isinstance(payload, str) else str(payload)
        lines_count = len(content.splitlines()) if content else 0
        result = {{
            "agent": self.name,
            "input_type": "{input_type}",
            "task": task,
            "lines_count": lines_count,
            "summary": f"{{self.name}} processed {{lines_count}} line(s) for task '{{task}}'",
        }}
        self.make_decision("{input_type}_processed", result["summary"], confidence=1.0, lines_count=lines_count)
        return result
'''
    target.write_text(code, encoding="utf-8")
    return target


def auto_create_pattern(
    registry: PatternRegistry,
    pattern_name: str,
    *,
    input_type: Optional[str] = None,
    tasks: Optional[Iterable[str]] = None,
    project_dir: Optional[Path] = None,
    write_files: bool = False,
    test_path: Optional[str] = None,
) -> Tuple[PatternSpec, BaseAgent]:
    """ينشئ ويسجل الباترن ووكيله المختص تلقائياً ويعيد (PatternSpec, agent)."""
    norm_name = _normalize_slug(pattern_name)
    if not norm_name.endswith("_pattern"):
        norm_name = f"{norm_name}_pattern"
    stem = norm_name[:-8]
    resolved_input = _normalize_slug(input_type or stem)
    task_list = list(tasks) if tasks else ["analyze"]
    default_task = task_list[0]
    class_name = f"{_to_class_prefix(stem)}Agent"
    scoped_test = test_path or f"tests/agents/specialists/test_{norm_name}.py"

    existing = registry.get_pattern(norm_name) if hasattr(registry, "get_pattern") else None
    if existing is not None:
        agent_cls = build_auto_specialist_class(class_name, resolved_input, default_task)
        return existing, agent_cls()

    if write_files and project_dir is not None:
        write_specialist_module(Path(project_dir), stem, class_name, resolved_input, default_task)

    agent_cls = build_auto_specialist_class(class_name, resolved_input, default_task)
    agent = agent_cls()

    specialists: Dict[Tuple[str, str], Tuple[str, Callable[[Any], Any]]] = {
        (resolved_input, t): (class_name, lambda x, _t=t: agent.process(x, task=_t))
        for t in task_list
    }

    spec = PatternSpec(
        name=norm_name,
        input_types=[resolved_input],
        tasks=task_list,
        specialists=specialists,
        pipelines=[f"{stem}_pipe"],
        tests=[scoped_test],
    )
    registry.register_pattern(spec)
    return spec, agent
