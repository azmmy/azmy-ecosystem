"""
Documentation Generator Module.
Generates clean Markdown documentation from Python source code using static AST analysis.
Zero external dependencies. Strictly lazy-loaded.
"""
from __future__ import annotations
from pathlib import Path
from typing import Dict, Any, List


def _make_doc_extractor(ast_mod):
    class _DocExtractor(ast_mod.NodeVisitor):
        """AST visitor that extracts documentation hierarchy."""

        def __init__(self):
            self.module_doc = ""
            self.classes: List[Dict[str, Any]] = []
            self.functions: List[Dict[str, Any]] = []
            self._current_class: Dict[str, Any] = None

        def visit_Module(self, node: ast_mod.Module):
            self.module_doc = ast_mod.get_docstring(node) or "No module description available."
            self.generic_visit(node)

        def visit_ClassDef(self, node: ast_mod.ClassDef):
            class_info = {
                "name": node.name,
                "doc": ast_mod.get_docstring(node) or "No description available.",
                "line": node.lineno,
                "methods": []
            }
            self._current_class = class_info
            self.classes.append(class_info)
            self.generic_visit(node)
            self._current_class = None

        def visit_FunctionDef(self, node: ast_mod.FunctionDef):
            self._process_function(node)

        def visit_AsyncFunctionDef(self, node: ast_mod.AsyncFunctionDef):
            self._process_function(node)

        def _process_function(self, node):
            func_info = {
                "name": node.name,
                "doc": ast_mod.get_docstring(node) or "No description available.",
                "line": node.lineno,
                "is_async": isinstance(node, ast_mod.AsyncFunctionDef),
                "args": [arg.arg for arg in node.args.args if arg.arg != 'self']
            }
            if self._current_class:
                self._current_class["methods"].append(func_info)
            else:
                self.functions.append(func_info)
    return _DocExtractor()

def generate_markdown(source: str, file_path: str = "<string>") -> str:
    """Generates Markdown documentation for the given Python source code."""
    import ast
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return "# Syntax Error: Unable to parse source code"

    extractor = _make_doc_extractor(ast)
    extractor.visit(tree)

    lines = [
        f"# Documentation for `{file_path}`",
        "",
        "## Module Overview",
        extractor.module_doc,
        ""
    ]

    if extractor.classes:
        lines.append("## Classes")
        for cls in extractor.classes:
            lines.append(f"### `{cls['name']}`")
            lines.append(f"*Defined at line {cls['line']}*")
            lines.append("")
            lines.append(cls['doc'])
            lines.append("")
            if cls['methods']:
                lines.append("#### Methods")
                for method in cls['methods']:
                    args_str = ", ".join(method['args'])
                    async_kw = "async " if method['is_async'] else ""
                    lines.append(f"- **`{async_kw}{method['name']}({args_str})`** (line {method['line']})")
                    lines.append(f"  > {method['doc']}")
                lines.append("")

    if extractor.functions:
        lines.append("## Functions")
        for func in extractor.functions:
            args_str = ", ".join(func['args'])
            async_kw = "async " if func['is_async'] else ""
            lines.append(f"### `{async_kw}{func['name']}({args_str})`")
            lines.append(f"*Defined at line {func['line']}*")
            lines.append("")
            lines.append(func['doc'])
            lines.append("")

    return "\n".join(lines)

def generate_docs_for_file(file_path: str, output_path: str = None) -> Dict[str, Any]:
    """Generates documentation for a Python file and optionally saves it to disk."""
    path = Path(file_path)
    if not path.exists():
        return {"success": False, "error": f"File not found: {file_path}"}

    if path.suffix != '.py':
        return {"success": False, "error": "Target file must be a Python (.py) file"}

    try:
        source = path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as e:
        return {"success": False, "error": f"Failed to read file: {str(e)}"}

    doc_markdown = generate_markdown(source, file_path)

    result = {
        "success": True,
        "source_file": file_path,
        "generated_markdown": doc_markdown
    }

    if output_path:
        try:
            out_path = Path(output_path)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(doc_markdown, encoding='utf-8')
            result["output_path"] = str(out_path)
        except OSError as e:
            result["success"] = False
            result["error"] = f"Failed to write output file: {str(e)}"

    return result
