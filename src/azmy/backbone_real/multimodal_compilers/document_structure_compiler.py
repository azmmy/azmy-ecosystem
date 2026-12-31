"""
Document Structure Compiler - مترجم بنية المستندات
يحول النصوص الهرمية إلى تمثيل JSON منظم. Zero external dependencies.
"""
import re
import json
from typing import List, Dict, Any

class DocumentStructureCompiler:
    def __init__(self):
        self._structure: List[Dict[str, Any]] = []

    def parse_markdown_like(self, text: str) -> List[Dict[str, Any]]:
        self._structure = []
        lines = text.split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            heading_match = re.match(r'^(#{1,6})\s+(.+)', line)
            if heading_match:
                current_section = {
                    "type": "heading", "level": len(heading_match.group(1)),
                    "title": heading_match.group(2), "content": []
                }
                self._structure.append(current_section)
            else:
                if current_section is not None:
                    current_section["content"].append(line)
                else:
                    self._structure.append({"type": "paragraph", "content": [line]})
        return self._structure

    def to_json(self) -> str:
        return json.dumps(self._structure, indent=2, ensure_ascii=False)
