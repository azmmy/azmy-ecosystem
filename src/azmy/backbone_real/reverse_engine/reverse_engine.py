"""
Reverse Engine - محرك التحليل العكسي
يحلل كود Python للوكلاء لاستخراج الهيكل العام والقدرات.
Zero external dependencies.
"""
import ast
from typing import List, Dict, Any

class ReverseEngine:
    def __init__(self, source_code: str):
        self.source_code = source_code
        self.tree = ast.parse(source_code)
        self.classes = []
        self.functions = []

    def analyze(self) -> Dict[str, Any]:
        """تحليل شامل لشجرة الـ AST"""
        for node in ast.walk(self.tree):
            if isinstance(node, ast.ClassDef):
                self.classes.append({
                    "name": node.name,
                    "methods": [m.name for m in node.body if isinstance(m, ast.FunctionDef)],
                    "bases": [b.id for b in node.bases if isinstance(b, ast.Name)]
                })
            elif isinstance(node, ast.FunctionDef) and not isinstance(node, ast.AsyncFunctionDef):
                # تجنب تكرار الدوال داخل الفئات إذا أردنا فصلها، أو نتركها هنا للدوال العامة
                if not any(node.name in c["methods"] for c in self.classes):
                    self.functions.append(node.name)
                    
        return {
            "classes": self.classes,
            "functions": self.functions,
            "total_lines": len(self.source_code.splitlines())
        }
