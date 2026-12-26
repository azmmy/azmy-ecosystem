"""مترجم سير العمل الآمن (Workflow Compiler) - بدون exec في النواة.

ملاحظة أمنية حول الحدود والمهلة الزمنية:
- المهلة الزمنية الافتراضية (timeout=10.0 ثوانٍ) تمثل حداً زمنياً أعلى لعملية
  التنفيذ الفرعية ولا تمثل عزل أمان كاملاً بحد ذاتها.
- العزل الفعلي لنظام الملفات والشبكة والموارد يعتمد على سياسات نظام التشغيل
  والبيئة المحيطة وليس على subprocess.run وحده.
"""
from typing import Dict, Any, Callable, List, Optional, Iterable, Set
from dataclasses import dataclass, field
import re
import tempfile
import subprocess
import sys
import os
import json
import logging

from ..sandbox.policy import SandboxPolicy

logger = logging.getLogger("backbone.workflow_compiler")

_ACTION_PATTERN = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_.:-]{0,63}$")
_MAX_CONFIG_JSON_CHARS = 8192

ALLOWED_WORKFLOW_ACTIONS: frozenset[str] = frozenset({
    "start",
    "init",
    "process",
    "noop",
    "echo",
    "log",
    "transform",
    "filter",
    "map",
    "reduce",
    "validate",
    "http.get",
    "http.post",
    "json.parse",
    "json.dump",
    "text.format",
    "file.read",
    "file.write",
    "agent.run",
    "tool.call",
})


def validate_action_name(
    action: Any,
    allowed_actions: Optional[Iterable[str]] = None,
) -> str:
    """Validate workflow action against a strict allowlist and safe format."""
    if not isinstance(action, str) or not _ACTION_PATTERN.fullmatch(action):
        raise ValueError(f"Unsafe or invalid workflow action format: {action!r}")

    allowset: Set[str] = (
        set(allowed_actions)
        if allowed_actions is not None
        else set(ALLOWED_WORKFLOW_ACTIONS)
    )
    if action not in allowset:
        raise ValueError(f"Workflow action is not in allowlist: {action!r}")
    return action


def _serialize_safe_json_literal(value: Any) -> str:
    """Serialize plain JSON-compatible config values safely into a Python literal."""
    try:
        encoded = json.dumps(value, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Unsupported or non-JSON-safe config value: {value!r}") from exc

    if len(encoded) > _MAX_CONFIG_JSON_CHARS:
        raise ValueError("Serialized config literal exceeds maximum allowed size")

    parsed = json.loads(encoded)
    if isinstance(parsed, str):
        escaped = parsed.replace("\\", "\\\\").replace("'", "\\'")
        return f"'{escaped}'"
    py_literal = re.sub(r"\btrue\b", "True", encoded)
    py_literal = re.sub(r"\bfalse\b", "False", py_literal)
    py_literal = re.sub(r"\bnull\b", "None", py_literal)
    return py_literal


@dataclass
class WorkflowNode:
    """عقدة في سير العمل"""
    node_id: str
    action: str
    config: Dict[str, Any] = field(default_factory=dict)


class WorkflowIR:
    """تمثيل وسيط لسير العمل"""
    def __init__(self, name: str):
        self.name = name
        self.nodes: List[WorkflowNode] = []

    def add_node(self, node: WorkflowNode) -> None:
        """إضافة عقدة إلى سير العمل"""
        self.nodes.append(node)


class WorkflowCompiler:
    """يحول سير العمل إلى كود Python قابل للتنفيذ بأمان.

    العزل الفعلي يعتمد على سياسات نظام التشغيل والبيئة المفلترة؛ بينما تمثل
    المهلة الزمنية (الافتراضية 10 ثوانٍ) حداً أقصى لزمن تنفيذ العملية الفرعية.
    """

    def __init__(
        self,
        tool_executor: Callable[[str, Dict], Any] = None,
        exec_timeout_s: float = 10.0,
        policy: Optional[SandboxPolicy] = None,
        allowed_actions: Optional[Iterable[str]] = None,
    ):
        if exec_timeout_s is None or exec_timeout_s <= 0:
            raise ValueError("exec_timeout_s must be positive")
        self.tool_executor = tool_executor or (lambda action, config: f"No executor for {action}")
        self.exec_timeout_s = float(exec_timeout_s)
        self.policy = policy or SandboxPolicy()
        self.allowed_actions: frozenset[str] = (
            frozenset(allowed_actions)
            if allowed_actions is not None
            else ALLOWED_WORKFLOW_ACTIONS
        )

    def _format_config_value(self, value: Any) -> str:
        """تنسيق قيمة المعامل - تحويل المراجع إلى results.get() وتسلسل القيم عبر JSON"""
        if isinstance(value, str) and value.startswith("$"):
            node_ref = value[1:]  # إزالة $
            if not node_ref.isidentifier():
                raise ValueError(f"Invalid workflow reference node_id: {node_ref!r}")
            return f"results.get('{node_ref}')"
        return _serialize_safe_json_literal(value)

    def compile_to_python(self, ir: WorkflowIR) -> str:
        """تحويل IR إلى كود Python"""
        lines = [
            f"# Workflow: {ir.name}",
            "def execute_workflow():",
            "    results = {}",
        ]

        for node in ir.nodes:
            node_id = node.node_id
            if not isinstance(node_id, str) or not node_id.isidentifier():
                raise ValueError(f"Invalid workflow node_id: {node_id!r}")
            action = validate_action_name(node.action, allowed_actions=self.allowed_actions)
            config = node.config

            if config:
                config_parts = []
                for k, v in config.items():
                    if not isinstance(k, str) or not k.isidentifier():
                        raise ValueError(f"Invalid config parameter name: {k!r}")
                    config_parts.append(f"{k}={self._format_config_value(v)}")
                config_str = ", ".join(config_parts)
                lines.append(f"    results['{node_id}'] = execute_tool('{action}', {config_str})")
            else:
                lines.append(f"    results['{node_id}'] = execute_tool('{action}')")

        lines.append("    return results")
        return "\n".join(lines)

    def compile_and_exec(self, ir: WorkflowIR) -> Dict[str, Any]:
        """تجميع وتنفيذ التدفق في عملية منفصلة مع بيئة مفلترة ومهلة زمنية محددة.

        ملاحظة: timeout (الافتراضي 10 ثوانٍ) هو حد أعلى فقط، والعزل الفعلي
        يعتمد على سياسات نظام التشغيل وليس على subprocess.run وحده.
        """
        code = self.compile_to_python(ir)

        full_code = code + "\n\n"
        full_code += "def execute_tool(action, *args, **kwargs):\n"
        full_code += "    # هذه الدالة سيتم استبدالها عند التنفيذ الفعلي\n"
        full_code += "    if kwargs:\n"
        full_code += "        return f'Executed {action} with {kwargs}'\n"
        full_code += "    if args:\n"
        full_code += "        return f'Executed {action} with {args}'\n"
        full_code += "    return f'Executed {action}'\n"
        full_code += "\n"
        full_code += "if __name__ == '__main__':\n"
        full_code += "    import json\n"
        full_code += "    try:\n"
        full_code += "        result = execute_workflow()\n"
        full_code += "        print(json.dumps(result, ensure_ascii=False))\n"
        full_code += "    except Exception as e:\n"
        full_code += "        print(json.dumps({'error': str(e)}, ensure_ascii=False))\n"

        filtered_env = self.policy.filter_env(dict(os.environ))

        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False, encoding="utf-8") as f:
            f.write(full_code)
            temp_path = f.name

        try:
            # timeout=10.0 افتراضياً هو حد زمني أعلى؛ العزل الفعلي يعتمد على سياسات نظام التشغيل
            result = subprocess.run(
                [sys.executable, temp_path],
                capture_output=True,
                text=True,
                timeout=self.exec_timeout_s,
                env=filtered_env,
            )

            if result.returncode != 0:
                raise RuntimeError(f"فشل تنفيذ سير العمل: {result.stderr}")

            try:
                return json.loads(result.stdout.strip())
            except json.JSONDecodeError:
                return {"raw_output": result.stdout.strip()}
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError(
                f"Workflow execution exceeded upper timeout ({self.exec_timeout_s}s) for '{ir.name}'"
            ) from exc
        finally:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
