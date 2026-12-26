"""محلل ملفات سير العمل الموحدة (n8n, Make.com, Zapier)"""
import json
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from pathlib import Path

@dataclass
class WorkflowNode:
    id: str
    name: str
    type: str
    parameters: Dict[str, Any]
    position: List[int] = field(default_factory=list)
    
    @property
    def is_function_node(self) -> bool:
        return any(keyword in self.type.lower() for keyword in ['function', 'code', 'script', 'custom'])
    
    @property
    def function_code(self) -> Optional[str]:
        if self.is_function_node:
            if 'functionCode' in self.parameters:
                return self.parameters.get('functionCode', '')
            if 'code' in self.parameters:
                return self.parameters.get('code', '')
            if 'config' in self.parameters and 'code' in self.parameters['config']:
                return self.parameters['config'].get('code', '')
        return None

@dataclass
class WorkflowConnection:
    source_node: str
    target_node: str
    connection_type: str = "main"

@dataclass
class ParsedWorkflow:
    id: str
    name: str
    platform: str
    nodes: List[WorkflowNode]
    connections: List[WorkflowConnection]
    is_active: bool = False
    
    def get_function_nodes(self) -> List[WorkflowNode]:
        return [node for node in self.nodes if node.is_function_node]

class WorkflowParser:
    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self.raw_data: Dict[str, Any] = {}
        self.parsed_workflow: Optional[ParsedWorkflow] = None
    
    def _detect_platform(self, data: Dict[str, Any]) -> str:
        if 'nodes' in data and 'connections' in data:
            return 'n8n'
        elif 'modules' in data or 'scenario' in data:
            return 'make'
        elif 'steps' in data or 'trigger' in data:
            return 'zapier'
        return 'unknown'

    def _parse_n8n(self, data: Dict[str, Any]) -> ParsedWorkflow:
        nodes = [
            WorkflowNode(
                id=str(n.get("id", "")).strip(),
                name=str(n.get("name", "")).strip(),
                type=str(n.get("type", "")).strip(),
                parameters=n.get("parameters", {}),
                position=n.get("position", [])
            ) for n in data.get("nodes", [])
        ]
        connections = []
        for src, conn_info in data.get("connections", {}).items():
            for conn_type, conn_list in conn_info.items():
                for conn_array in conn_list:
                    for conn in conn_array:
                        target = str(conn.get("node", "")).strip()
                        if target:
                            connections.append(WorkflowConnection(str(src).strip(), target, str(conn_type)))
        
        return ParsedWorkflow(
            id=str(data.get("id", "")).strip(),
            name=str(data.get("name", "Unknown n8n Workflow")).strip(),
            platform='n8n',
            nodes=nodes,
            connections=connections,
            is_active=bool(data.get("active", False))
        )

    def _parse_make(self, data: Dict[str, Any]) -> ParsedWorkflow:
        modules = data.get("modules", data.get("scenario", {}).get("modules", []))
        nodes = []
        connections = []
        
        for i, mod in enumerate(modules):
            node = WorkflowNode(
                id=str(mod.get("id", f"mod_{i}")).strip(),
                name=str(mod.get("name", mod.get("module", "Unknown Module"))).strip(),
                type=str(mod.get("module", "")).strip(),
                parameters=mod.get("parameters", mod.get("mapper", {})),
                position=mod.get("position", [i * 100, 0])
            )
            nodes.append(node)
            if i > 0:
                connections.append(WorkflowConnection(str(modules[i-1].get("id", "")), str(mod.get("id", "")), "sequential"))
                
        return ParsedWorkflow(
            id=str(data.get("id", data.get("scenario", {}).get("id", "make-unknown"))).strip(),
            name=str(data.get("name", data.get("scenario", {}).get("name", "Unknown Make Scenario"))).strip(),
            platform='make',
            nodes=nodes,
            connections=connections,
            is_active=bool(data.get("active", data.get("scenario", {}).get("active", False)))
        )

    def _parse_zapier(self, data: Dict[str, Any]) -> ParsedWorkflow:
        steps = data.get("steps", [])
        nodes = []
        connections = []
        
        for i, step in enumerate(steps):
            node = WorkflowNode(
                id=str(step.get("id", f"step_{i}")).strip(),
                name=str(step.get("name", step.get("key", "Unknown Step"))).strip(),
                type=str(step.get("key", "")).strip(),
                parameters={"config": step.get("config", {})},
                position=[i * 100, 0]
            )
            nodes.append(node)
            if i > 0:
                connections.append(WorkflowConnection(str(steps[i-1].get("id", "")), str(step.get("id", "")), "sequential"))
                
        return ParsedWorkflow(
            id=str(data.get("id", "zapier-unknown")).strip(),
            name=str(data.get("title", data.get("name", "Unknown Zapier Zap"))).strip(),
            platform='zapier',
            nodes=nodes,
            connections=connections,
            is_active=bool(data.get("active", True))
        )

    def parse(self) -> ParsedWorkflow:
        if not self.file_path.exists():
            raise FileNotFoundError(f"الملف غير موجود: {self.file_path}")
        
        with open(self.file_path, 'r', encoding='utf-8') as f:
            self.raw_data = json.load(f)
        
        platform = self._detect_platform(self.raw_data)
        
        if platform == 'n8n':
            self.parsed_workflow = self._parse_n8n(self.raw_data)
        elif platform == 'make':
            self.parsed_workflow = self._parse_make(self.raw_data)
        elif platform == 'zapier':
            self.parsed_workflow = self._parse_zapier(self.raw_data)
        else:
            raise ValueError("تنسيق ملف سير العمل غير مدعوم أو غير معروف.")
            
        return self.parsed_workflow
