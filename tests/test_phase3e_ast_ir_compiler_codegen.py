"""Tests for Phase 3-e lazy ast, ir, compiler, and code_generation APIs."""

import pytest


def test_ast_lazy_exports() -> None:
    import azmy.ast as ast_pkg

    for sym in (
        "get_go_parser",
        "get_rust_parser",
        "get_java_kotlin_parser",
        "get_c_cpp_parser",
        "decompile",
    ):
        assert hasattr(ast_pkg, sym)


def test_ir_lazy_exports() -> None:
    import azmy.ir as ir_pkg

    for sym in (
        "analyze",
        "dce",
        "constant_folding",
        "sequential_fusion",
        "optimize",
        "IRNode",
        "IREdge",
        "ExecutionMode",
        "IRGraph",
        "SemanticASTAnalyzer",
    ):
        assert hasattr(ir_pkg, sym)


def test_compiler_lazy_exports() -> None:
    import azmy.compiler as compiler_pkg

    for sym in (
        "HIPCodeGenerator",
        "ComputeNode",
        "DistributedShard",
        "DistributedPipelineOrchestrator",
        "JITExecutionRuntime",
        "MLIROperation",
        "BackboneMLIRModule",
    ):
        assert hasattr(compiler_pkg, sym)


def test_code_generation_lazy_exports() -> None:
    import azmy.code_generation as codegen_pkg

    for sym in (
        "CodeGenerator",
        "ValidationResult",
        "GeneratedCodeValidator",
        "TemplateEngine",
    ):
        assert hasattr(codegen_pkg, sym)


def test_unknown_attr_raises() -> None:
    import azmy.ast as ast_pkg
    import azmy.code_generation as codegen_pkg
    import azmy.compiler as compiler_pkg
    import azmy.ir as ir_pkg

    with pytest.raises(AttributeError):
        _ = ast_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = ir_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = compiler_pkg.DoesNotExist
    with pytest.raises(AttributeError):
        _ = codegen_pkg.DoesNotExist
