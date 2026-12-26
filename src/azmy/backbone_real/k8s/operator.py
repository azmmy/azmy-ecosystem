from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class AgentDeploymentSpec:
    name: str
    replicas: int = 1
    cpu_limit: str = "1"
    memory_limit: str = "2Gi"
    isolation_type: str = "subprocess"
    env_filter: str = "strict"


class KubernetesAgentOperator:
    def __init__(self) -> None:
        self.deployments: Dict[str, Dict[str, Any]] = {}

    def reconcile(self, spec: AgentDeploymentSpec) -> Dict[str, Any]:
        state = {
            "name": spec.name,
            "desired_replicas": spec.replicas,
            "ready_replicas": spec.replicas,
            "isolation": {"type": spec.isolation_type, "env_filter": spec.env_filter},
            "resources": {"cpu": spec.cpu_limit, "memory": spec.memory_limit},
            "status": "Running",
        }
        self.deployments[spec.name] = state
        return state

    def scale(self, name: str, replicas: int) -> Dict[str, Any]:
        if name not in self.deployments:
            raise KeyError(f"Deployment {name} not found")
        self.deployments[name]["desired_replicas"] = replicas
        self.deployments[name]["ready_replicas"] = replicas
        return self.deployments[name]
