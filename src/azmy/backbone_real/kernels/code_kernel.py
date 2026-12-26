"""Lazy-loaded, isolated CodeKernel routing add-on invocations through AgentPipeManager."""
from __future__ import annotations

from typing import Any, Dict, List

def _audit():
    import sys
    pkg = sys.modules.get("backbone_agents.kernels")
    inst = getattr(pkg, "audit_kernel", None) if pkg is not None else None
    if inst is not None and hasattr(inst, "record"):
        return inst
    from .audit_kernel import AuditKernel
    return AuditKernel(auto_start=True)

from .base import BaseKernel, IsolationError
from .pipes import pipe_manager


class CodeKernel(BaseKernel):
    """Strictly isolated kernel for code generation, parsing, and static inspection via pipes."""

    name: str = "code"
    allowed_addons = frozenset({"ast_parsers_addon"})

    def _extract_entities(self, parsers_mod: Any, source: str, language: str) -> List[str]:
        lang_key = (language or "python").strip().lower()
        canonical = {
            "py": "python",
            "pyi": "python",
            "c#": "csharp",
            "cs": "csharp",
            "rb": "ruby",
            "rake": "ruby",
            "c++": "c_cpp",
            "cpp": "c_cpp",
            "cc": "c_cpp",
            "c": "c_cpp",
            "go": "golang",
            "java": "java_kotlin",
            "kotlin": "java_kotlin",
            "kt": "java_kotlin",
            "js": "javascript",
            "ts": "javascript",
            "rs": "rust",
        }.get(lang_key, lang_key)

        target_mod = parsers_mod
        getter = getattr(parsers_mod, f"get_{canonical}_parser", None)
        if callable(getter):
            resolved = getter()
            if hasattr(resolved, "name"):
                parsed = resolved(source)
                return [getattr(item, "name", str(item)) for item in parsed]
            target_mod = resolved

        for fn_name in (f"parse_{canonical}_code", "parse_code"):
            fn = getattr(target_mod, fn_name, None)
            if callable(fn):
                parsed = fn(source)
                return [getattr(item, "name", str(item)) for item in parsed]
        return []

    def analyze_or_generate(
        self,
        source_or_spec: str,
        language: str = "python",
        mode: str = "analyze",
    ) -> Dict[str, Any]:
        _audit().inspect_text(source_or_spec, source="code_kernel_input")
        entities: List[str] = []
        inv_id: str | None = None
        agent_name: str | None = None

        if mode == "analyze":
            try:
                inv = pipe_manager.invoke(
                    source_kernel=self.name,
                    addon_name="ast_parsers_addon",
                    payload={"language": language, "mode": mode},
                )
                inv_id = inv.invocation_id
                agent_name = inv.agent_name
                self._loaded = True
                mod_path = (inv.result or {}).get("module", "backbone_agents.ast.parsers")
                parsers_mod = self._submodules.get(mod_path)
                if parsers_mod is None:
                    from importlib import import_module

                    parsers_mod = import_module(mod_path)
                    self._submodules[mod_path] = parsers_mod
                entities = self._extract_entities(parsers_mod, source_or_spec, language)
            except IsolationError as exc:
                _audit().record("code_kernel", "isolation_blocked", "denied", str(exc))
                raise
            except Exception as exc:
                _audit().record("code_kernel", "ast_parse", "fallback", str(exc))
        else:
            _audit().record("code_kernel", "generate_spec", "ok", f"lang={language}")

        _audit().record("code_kernel", mode, "ok", f"lang={language}, entities={len(entities)}")
        return {
            "kernel": self.name,
            "mode": mode,
            "language": language,
            "entities": entities,
            "agent": agent_name,
            "invocation_id": inv_id,
        }

    def status(self) -> Dict[str, Any]:
        return {
            "kernel": self.name,
            "loaded": self._loaded,
            "allowed_addons": sorted(self._allowed_addons),
            "submodules": list(self._submodules.keys()),
        }
