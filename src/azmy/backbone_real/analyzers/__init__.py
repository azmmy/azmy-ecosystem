"""
Analyzers Factory Module.
Provides lazy-loaded access to specific analyzers to maintain core isolation.
"""
from typing import Any, Dict

def get_pdf_analyzer():
    from . import pdf_analyzer
    return pdf_analyzer.analyze_pdf

def get_image_analyzer():
    from . import image_analyzer
    return image_analyzer.analyze_image

def get_complexity_analyzer():
    from . import complexity_analyzer
    return complexity_analyzer

def get_security_scanner():
    from . import security_scanner
    return security_scanner

def get_performance_profiler():
    from . import performance_profiler
    return performance_profiler

def get_dependency_analyzer():
    from . import dependency_analyzer
    return dependency_analyzer

def analyze_file(file_path: str) -> Dict[str, Any]:
    ext = file_path.lower().split('.')[-1]

    if ext == 'pdf':
        return get_pdf_analyzer()(file_path)
    elif ext in ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp']:
        return get_image_analyzer()(file_path)
    elif ext == 'py':
        complexity = get_complexity_analyzer().analyze_file(file_path).to_dict()
        security = get_security_scanner().scan_file(file_path).to_dict()
        performance = get_performance_profiler().profile_file(file_path).to_dict()
        dependencies = get_dependency_analyzer().analyze_file(file_path)
        return {
            "file_path": file_path,
            "complexity": complexity,
            "security": security,
            "performance": performance,
            "dependencies": {
                "imports": dependencies.imports,
                "from_imports": dependencies.from_imports,
                "total": len(dependencies.imports) + len(dependencies.from_imports)
            }
        }
    else:
        return {"success": False, "error": f"Unsupported file type: {ext}"}
from importlib import import_module as _import_module

_LAZY_SUBMODULES = {
    "pdf_analyzer": ".pdf_analyzer",
    "image_analyzer": ".image_analyzer",
    "complexity_analyzer": ".complexity_analyzer",
    "security_scanner": ".security_scanner",
    "performance_profiler": ".performance_profiler",
    "dependency_analyzer": ".dependency_analyzer",
}

__all__ = [
    "get_pdf_analyzer",
    "get_image_analyzer",
    "get_complexity_analyzer",
    "get_security_scanner",
    "get_performance_profiler",
    "get_dependency_analyzer",
    "analyze_file",
    *_LAZY_SUBMODULES.keys(),
]


def __getattr__(name: str):
    rel_mod = _LAZY_SUBMODULES.get(name)
    if rel_mod is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = _import_module(rel_mod, package=__name__)
    globals()[name] = mod
    return mod
