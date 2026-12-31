"""
Visual Schema Compiler - مترجم المخططات البصرية. Zero external dependencies.
"""
import re
from typing import Dict, Any, List

class VisualSchemaCompiler:
    def parse_flowchart_text(self, text: str) -> Dict[str, Any]:
        nodes = set()
        edges = []
        for line in text.split('\n'):
            line = line.strip()
            if not line or line.startswith('//') or line.startswith('#'):
                continue
            match = re.match(r'(\w+)\s*(?:--\s*"([^"]*)"\s*-->|-->|->)\s*(\w+)', line)
            if match:
                source, label, target = match.group(1), match.group(2) or "connects_to", match.group(3)
                nodes.update([source, target])
                edges.append({"source": source, "target": target, "label": label})
        return {"type": "flowchart", "nodes": list(nodes), "edges": edges}
