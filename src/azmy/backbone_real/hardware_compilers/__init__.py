"""
Hardware Compilers Module - مترجمات التمثيل الوسيط والعتاد الرسومي
"""
from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "MLIR_Dialect_Compiler": (".mlir_dialect_compiler", "MLIR_Dialect_Compiler"),
    "MLIR_Operation": (".mlir_dialect_compiler", "MLIR_Operation"),
    "PTX_SASS_Analyzer": (".ptx_sass_analyzer", "PTX_SASS_Analyzer"),
    "Bottleneck": (".ptx_sass_analyzer", "Bottleneck"),
    "SPIRV_OpenCL_Compiler": (".spirv_opencl_compiler", "SPIRV_OpenCL_Compiler"),
    "Kernel": (".spirv_opencl_compiler", "Kernel"),
}


def __getattr__(name: str):
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    mod = _import_module(target[0], package=__name__)
    value = getattr(mod, target[1])
    globals()[name] = value
    return value

__all__ = [
    "MLIR_Dialect_Compiler", "MLIR_Operation",
    "PTX_SASS_Analyzer", "Bottleneck",
    "SPIRV_OpenCL_Compiler", "Kernel"
]
__version__ = "1.0.0"
