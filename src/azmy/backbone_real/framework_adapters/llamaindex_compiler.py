"""
LlamaIndex Compiler - محول LlamaIndex
يحول مواصفات الوكلاء إلى مواصفات QueryEngine و Tools متوافقة مع LlamaIndex.
Zero external dependencies.
"""
import json
from typing import Dict, Any, List

class LlamaIndexCompiler:
    def generate_tool_spec_json(self, name: str, description: str, parameters: List[Dict[str, Any]]) -> str:
        """توليد مواصفات أداة LlamaIndex بصيغة JSON"""
        properties = {}
        required = []
        for param in parameters:
            properties[param["name"]] = {
                "type": param.get("type", "string"),
                "description": param.get("description", "")
            }
            if param.get("required", True):
                required.append(param["name"])
                
        spec = {
            "name": name,
            "description": description,
            "fn_schema": {
                "type": "object",
                "properties": properties,
                "required": required
            }
        }
        return json.dumps(spec, indent=2, ensure_ascii=False)

    def generate_query_engine_prompt(self, agent_role: str, agent_goal: str) -> str:
        """توليد موجه نظام لـ QueryEngine"""
        return f"""أنت وكيل متخصص بدور: {agent_role}.
هدفك الأساسي هو: {agent_goal}.
قم بالإجابة على الاستفسارات بدقة باستخدام الأدوات المتاحة لك فقط."""
