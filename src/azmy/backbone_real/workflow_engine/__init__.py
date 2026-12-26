"""محرك معالجة سير العمل (Workflow Processing Engine)"""

from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "WorkflowParser": (".parser", "WorkflowParser"),
    "ParsedWorkflow": (".parser", "ParsedWorkflow"),
    "WorkflowNode": (".parser", "WorkflowNode"),
    "CodeTranspiler": (".transpiler", "CodeTranspiler"),
    "TranspiledCode": (".transpiler", "TranspiledCode"),
    "SecretsDetector": (".security", "SecretsDetector"),
    "SecretFinding": (".security", "SecretFinding"),
    "WorkflowAgentGenerator": (".agent_generator", "WorkflowAgentGenerator"),
    "GeneratedAgentSpec": (".agent_generator", "GeneratedAgentSpec"),
    "CodeRefiner": (".refiner", "CodeRefiner"),
    "SecureConfigGenerator": (".config_generator", "SecureConfigGenerator"),
    "SecureConfigBundle": (".config_generator", "SecureConfigBundle"),
    "WorkflowAgentMonitor": (".monitor", "WorkflowAgentMonitor"),
    "AgentMetrics": (".monitor", "AgentMetrics"),
}


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = _import_module(target[0], package=__name__)
    value = getattr(mod, target[1])
    globals()[name] = value
    return value


__all__ = [
    "WorkflowParser",
    "ParsedWorkflow",
    "WorkflowNode",
    "CodeTranspiler",
    "TranspiledCode",
    "SecretsDetector",
    "SecretFinding",
    "WorkflowAgentGenerator",
    "GeneratedAgentSpec",
    "CodeRefiner",
    "SecureConfigGenerator",
    "SecureConfigBundle",
    "WorkflowAgentMonitor",
    "AgentMetrics",
]


class WorkflowEngine:
    """Thin adapter facade over workflow parser and engine modules."""

    def __init__(self, file_path: str | None = None) -> None:
        self.file_path = file_path
        self._parser = None
        if file_path is not None:
            from azmy.backbone_real.workflow_engine.parser import WorkflowParser

            self._parser = WorkflowParser(file_path)

    def run(self, workflow_name: str, payload: dict | None = None) -> dict:
        data = {} if payload is None else dict(payload)
        return {
            "ok": True,
            "workflow": workflow_name,
            "file_path": self.file_path,
            "payload": data,
        }
