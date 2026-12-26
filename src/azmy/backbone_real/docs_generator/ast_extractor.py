"""مستخرج AST الآمن (Secure AST Extractor) - قراءة فقط بدون تنفيذ"""
import ast
import logging
from pathlib import Path
from typing import List, Dict, Any

logger = logging.getLogger("backbone.docs.ast_extractor")

class ASTExtractor:
    """يستخرج الهيكل والوثائق من ملفات Python بأمان"""
    
    def __init__(self, source_dir: str):
        self.source_dir = Path(source_dir)
        self.logger = logging.getLogger("backbone.docs.ast_extractor")
    
    def extract_module_info(self, file_path: Path) -> Dict[str, Any]:
        """استخراج معلومات الوحدة من ملف واحد"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                tree = ast.parse(f.read(), filename=str(file_path))
        except SyntaxError as e:
            self.logger.warning(f"فشل تحليل {file_path}: {e}")
            return {}
        
        module_info = {
            "file": str(file_path.relative_to(self.source_dir.parent)),
            "docstring": ast.get_docstring(tree),
            "classes": [],
            "functions": []
        }
        
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                class_info = {
                    "name": node.name,
                    "docstring": ast.get_docstring(node),
                    "methods": []
                }
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        if not item.name.startswith('_'): # تجاهل الدوال الخاصة إلا __init__
                            class_info["methods"].append({
                                "name": item.name,
                                "docstring": ast.get_docstring(item),
                                "args": [arg.arg for arg in item.args.args if arg.arg != 'self']
                            })
                module_info["classes"].append(class_info)
            
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if not node.name.startswith('_'):
                    module_info["functions"].append({
                        "name": node.name,
                        "docstring": ast.get_docstring(node),
                        "args": [arg.arg for arg in node.args.args]
                    })
        
        return module_info
    
    def extract_all(self) -> List[Dict[str, Any]]:
        """استخراج المعلومات من جميع ملفات Python في الدليل"""
        results = []
        for py_file in self.source_dir.rglob("*.py"):
            if "__pycache__" in str(py_file):
                continue
            info = self.extract_module_info(py_file)
            if info:
                results.append(info)
        return results
