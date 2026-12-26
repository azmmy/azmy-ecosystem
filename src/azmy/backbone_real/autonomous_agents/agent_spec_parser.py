"""
Agent Specification Parser - محلل مواصفات الوكلاء
يحلل مواصفات الوكلاء من صيغ JSON/YAML مبسطة.
Zero external dependencies.
"""
import json
from typing import Dict, Any, List
from dataclasses import dataclass, field


@dataclass
class AgentSpec:
    name: str
    description: str
    capabilities: List[str]
    tools: List[str]
    permissions: Dict[str, Any] = field(default_factory=dict)
    constraints: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "capabilities": self.capabilities,
            "tools": self.tools,
            "permissions": self.permissions,
            "constraints": self.constraints
        }


class AgentSpecParser:
    """محلل مواصفات الوكلاء من JSON أو نص مبسط"""

    def parse_json(self, json_spec: str) -> AgentSpec:
        """تحليل مواصفة من JSON"""
        data = json.loads(json_spec)

        required_fields = ["name", "description", "capabilities", "tools"]
        for req_field in required_fields:
            if req_field not in data:
                raise ValueError(f"Missing required field: {req_field}")

        return AgentSpec(
            name=data["name"],
            description=data["description"],
            capabilities=data["capabilities"],
            tools=data["tools"],
            permissions=data.get("permissions", {}),
            constraints=data.get("constraints", [])
        )

    def parse_yaml_like(self, yaml_text: str) -> AgentSpec:
        """تحليل مواصفة من نص YAML مبسط"""
        lines = [line.strip() for line in yaml_text.split('\n') if line.strip() and not line.strip().startswith('#')]

        spec_dict = {}
        current_key = None
        current_list = []

        for line in lines:
            if ':' in line and not line.startswith('-'):
                key, value = line.split(':', 1)
                key = key.strip()
                value = value.strip()

                if current_key and current_list:
                    spec_dict[current_key] = current_list
                    current_list = []

                current_key = key
                if value:
                    spec_dict[key] = value
            elif line.startswith('-'):
                item = line[1:].strip()
                current_list.append(item)

        if current_key and current_list:
            spec_dict[current_key] = current_list

        # تحويل القوائم النصية إلى قوائم حقيقية
        for key in ["capabilities", "tools", "constraints"]:
            if key in spec_dict and isinstance(spec_dict[key], str):
                spec_dict[key] = [x.strip() for x in spec_dict[key].split(',')]

        return AgentSpec(
            name=spec_dict.get("name", "unnamed_agent"),
            description=spec_dict.get("description", ""),
            capabilities=spec_dict.get("capabilities", []),
            tools=spec_dict.get("tools", []),
            permissions=spec_dict.get("permissions", {}),
            constraints=spec_dict.get("constraints", [])
        )
