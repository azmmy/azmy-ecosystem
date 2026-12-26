"""
Specification Parser - محلل المواصفات
يحول المواصفات النصية (YAML-like مبسط) إلى تمثيل وسيط (Workflow IR).
Zero external dependencies. Uses built-in 're'.
"""
import re
from typing import Dict, Any
from .workflow_ir import WorkflowIR, WorkflowNode


class SpecificationParser:
    """محلل مواصفات نصية بسيط وقوي بدون اعتماديات خارجية"""

    def parse(self, spec_text: str) -> WorkflowIR:
        lines = [line.strip() for line in spec_text.split('\n') if line.strip() and not line.strip().startswith('#')]
        if not lines:
            raise ValueError("Empty specification")

        # السطر الأول يجب أن يكون تعريف اسم التدفق
        wf_match = re.match(r'^workflow:\s*(\w+)', lines[0])
        if not wf_match:
            raise ValueError("Specification must start with 'workflow: <name>'")

        ir = WorkflowIR(name=wf_match.group(1))

        # تحليل الخطوات
        for line in lines[1:]:
            if line.startswith('step:'):
                # الصيغة: step: action_name {key: "value", key2: "value2"}
                match = re.match(r'^step:\s+(\w+)\s+\{(.*)\}$', line)
                if not match:
                    raise ValueError(f"Invalid step format: {line}. Expected: step: action {{key: value}}")

                action = match.group(1)
                config_str = match.group(2)

                config = {}
                depends_on = []

                # استخراج أزواج المفتاح: القيمة
                pairs = re.findall(r'(\w+)\s*:\s*("[^"]*"|\'[^\']*\'|\w+)', config_str)
                for key, val in pairs:
                    val = val.strip('"\'')
                    config[key] = val
                    
                    # تتبع الاعتماديات (مثل: input: "$prev")
                    if key == 'input' and val.startswith('$'):
                        depends_on.append(val[1:])

                node_id = f"node_{len(ir.nodes) + 1}"
                ir.add_node(WorkflowNode(
                    node_id=node_id,
                    action=action,
                    config=config,
                    depends_on=depends_on
                ))

        return ir

    def parse_json(self, json_spec: str) -> WorkflowIR:
        """بديل: تحليل مواصفة بصيغة JSON (أكثر صرامة)"""
        import json
        data = json.loads(json_spec)
        ir = WorkflowIR(name=data.get("workflow", "unnamed"), description=data.get("description", ""))
        
        for idx, step in enumerate(data.get("steps", [])):
            action = step.get("action", "unknown")
            config = step.get("config", {})
            depends_on = []
            
            if "input" in config and isinstance(config["input"], str) and config["input"].startswith("$"):
                depends_on.append(config["input"][1:])
                
            ir.add_node(WorkflowNode(
                node_id=f"node_{idx + 1}",
                action=action,
                config=config,
                depends_on=depends_on
            ))
        return ir
