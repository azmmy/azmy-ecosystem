"""
LangChain Compiler - محول LangChain
يحول مواصفات الوكلاء إلى هياكل Tool Schema متوافقة مع LangChain.
Zero external dependencies.
"""
import json
from typing import Dict, Any, List

class LangChainCompiler:
    def generate_tool_schema_json(self, name: str, description: str, args: Dict[str, Dict[str, Any]]) -> str:
        """توليد مخطط أداة LangChain بصيغة JSON"""
        schema = {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": args,
                "required": list(args.keys())
            }
        }
        return json.dumps(schema, indent=2, ensure_ascii=False)
