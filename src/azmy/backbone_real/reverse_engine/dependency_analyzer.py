"""
Dependency Analyzer - محلل الاعتماديات (مصحح)
"""
import ast
import os
from pathlib import Path
from typing import List, Dict, Optional, Union

STDLIB_MODULES = {
    "ast", "json", "re", "time", "os", "sys", "math", "random",
    "collections", "itertools", "functools", "typing", "dataclasses",
    "urllib", "http", "hashlib", "hmac", "io", "csv", "textwrap",
    "pathlib", "threading", "datetime", "asyncio", "enum", "uuid",
    "copy", "string", "difflib", "pprint", "contextlib", "mmap",
    "resource", "secrets", "logging", "inspect", "tempfile", "base64",
    "importlib", "subprocess", "shutil", "socket", "struct", "zlib", "gzip",
    "argparse", "traceback", "warnings", "weakref", "types", "abc",
    "tracemalloc", "queue", "operator", "statistics", "graphlib", "io"
}


def _discover_project_root() -> Path:
    start = Path.cwd().resolve()
    for candidate in (start, *start.parents):
        if (candidate / "pyproject.toml").exists() or (candidate / "src").is_dir():
            return candidate
    return start


class DependencyAnalyzer:
    def __init__(self, source_code: str, root_dir: Optional[Union[str, Path]] = None):
        self.tree = ast.parse(source_code)
        self.root_dir = Path(root_dir).resolve() if root_dir is not None else _discover_project_root()
        self.dependencies: List[str] = []
        self.external_dependencies: List[str] = []

    def analyze(self) -> Dict[str, object]:
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self._classify(alias.name.split('.')[0])
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0 and node.module:
                    self._classify(node.module.split('.')[0])
        return {
            "all_dependencies": list(set(self.dependencies)),
            "external_dependencies": list(set(self.external_dependencies)),
            "is_pure_stdlib": len(self.external_dependencies) == 0
        }

    def _is_internal_module(self, module_name: str) -> bool:
        search_roots = [self.root_dir, self.root_dir / "src", Path.cwd().resolve()]
        seen: set[Path] = set()
        for base in search_roots:
            if base in seen:
                continue
            seen.add(base)
            pkg_dir = base / module_name
            py_file = base / f"{module_name}.py"
            if pkg_dir.is_dir() or py_file.is_file() or os.path.exists(py_file):
                return True
        return False

    def _classify(self, module_name: str):
        self.dependencies.append(module_name)
        if module_name not in STDLIB_MODULES:
            if not self._is_internal_module(module_name):
                self.external_dependencies.append(module_name)
