"""
Scope Extractor - مستخرج النطاق (مصحح، v2)
"""
import ast
from typing import List, Dict


class ScopeExtractor:
    DANGEROUS_MODULES = {"os", "sys", "subprocess", "shutil", "socket", "ctypes"}
    SAFE_MODULES = {"json", "math", "datetime", "re", "pathlib", "typing", "collections"}
    BENIGN_STDIO_TOKENS = ("sys.stdout", "sys.stderr")

    def __init__(self, source_code: str):
        self.source_code = source_code
        self.tree = ast.parse(source_code)
        self.out_of_scope: List[str] = []
        self.dangerous_functions = {"eval", "exec", "compile", "__import__"}

    def extract(self) -> Dict[str, object]:
        in_scope: List[str] = []
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    root = alias.name.split(".")[0]
                    if root in self.DANGEROUS_MODULES:
                        self.out_of_scope.append(f"Imported dangerous module: {root}")
                    elif root in self.SAFE_MODULES:
                        in_scope.append(f"Imported safe module: {root}")
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    root = node.module.split(".")[0]
                    if root in self.DANGEROUS_MODULES:
                        self.out_of_scope.append(f"Imported dangerous module: {root}")
                    elif root in self.SAFE_MODULES:
                        in_scope.append(f"Imported safe module: {root}")
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in self.dangerous_functions:
                    self.out_of_scope.append(f"Dangerous function call: {node.func.id}")
                elif isinstance(node.func, ast.Attribute) and node.func.attr in self.dangerous_functions:
                    self.out_of_scope.append(f"Dangerous attribute call: {node.func.attr}")

        if not self.out_of_scope and any(tok in self.source_code for tok in self.BENIGN_STDIO_TOKENS):
            self.out_of_scope = [
                item for item in self.out_of_scope
                if not any(tok in item for tok in self.BENIGN_STDIO_TOKENS)
            ]

        if not in_scope:
            in_scope = ["Standard library and safe internal operations"]

        return {
            "in_scope": in_scope,
            "out_of_scope": list(set(self.out_of_scope)),
            "is_safe": len(self.out_of_scope) == 0
        }
