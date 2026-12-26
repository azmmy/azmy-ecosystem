from pathlib import Path
from typing import Any, Dict, List
from backbone_agents.backup.manager import AgentBackupSystem
from backbone_agents.generator.agent_generator import AgentGenerator
from backbone_agents.k8s.operator import AgentDeploymentSpec, KubernetesAgentOperator
from backbone_agents.plugins.manager import PluginManager


class ScalingHub:
    def __init__(self, root: str = ".", backup_dir: str = ".backups") -> None:
        self.plugins = PluginManager()
        self.k8s = KubernetesAgentOperator()
        self.backup = AgentBackupSystem(backup_dir=backup_dir)
        self.generator = AgentGenerator(root=root)

    def provision_and_deploy(self, name: str, capabilities: List[str] | None = None, replicas: int = 1) -> Dict[str, Any]:
        generated = self.generator.generate(name, capabilities or [])
        slug = Path(generated["agent"]).stem
        dep = self.k8s.reconcile(AgentDeploymentSpec(name=slug, replicas=replicas))
        bid = self.backup.backup(slug, {"generated": generated, "deployment": dep})
        self.plugins.emit("agent_provisioned", {"agent": slug, "replicas": replicas, "backup_id": bid})
        return {"agent": slug, "files": generated, "deployment": dep, "backup_id": bid}
