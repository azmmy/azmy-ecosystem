"""Lazy registry for the 33 backbone specialist agents."""

from __future__ import annotations

import importlib
from typing import Any

from azmy.adapters._errors import AdapterUnavailableError

SPECIALIST_AGENTS: tuple[str, ...] = (
    "arts_domain_agent",
    "audio_agent",
    "audit_release_agent",
    "backbone_full_capabilities_studio",
    "body_chemistry_agent",
    "code_agent",
    "commercial_marketing_agent",
    "content_studio_agent",
    "defense_domain_agent",
    "digest_agent",
    "domain_prototype_studio",
    "education_domain_agent",
    "environmental_domain_agent",
    "library_forge_agent",
    "logic_gates_agent",
    "media_agents",
    "medical_health_agent",
    "multi_user_social_agent",
    "multilingual_interface",
    "niche_growth_agent",
    "pdf_agent",
    "project_template_studio",
    "prompt_studio_agent",
    "reverse_engineering_agent",
    "social_engagement_agent",
    "sports_domain_agent",
    "task_image_output_viewer",
    "task_output_guard",
    "trading_agent",
    "video_agent",
    "video_script_studio_agent",
    "vision_agent",
    "web_discovery_studio",
)


class SpecialistAgentRegistry:
    """Isolation-safe lazy loader for specialist agents.

    Targets modules under backbone_agents.agents.
    """

    backbone_linked: bool = False
    _loaded: bool = False
    _load_error: str | None = None

    def __init__(self, allow_fallback: bool = True) -> None:
        self._allow_fallback = allow_fallback
        self._agents_pkg: Any = None
        self._cache: dict[str, Any] = {}

    def _lazy_load(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        try:
            self._agents_pkg = importlib.import_module(
                "backbone_agents.agents"
            )
            self.backbone_linked = True
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            ValueError,
            TypeError,
            TimeoutError,
            OSError,
        ) as exc:
            self._load_error = f"{type(exc).__name__}: {exc}"
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    f"backbone_agents.agents unavailable "
                    f"(strict mode): {self._load_error}"
                ) from exc

    def list_specialists(self) -> list[str]:
        """Return the 33 registered specialist agent names."""
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked and not self._allow_fallback:
            raise AdapterUnavailableError(
                self._load_error or "specialist agents backbone not linked"
            )
        return list(SPECIALIST_AGENTS)

    def resolve(self, name: str) -> Any:
        """Lazily import and cache a specialist agent module by name."""
        if name not in SPECIALIST_AGENTS:
            raise ValueError(f"Unknown specialist agent: {name}")
        if name in self._cache:
            return self._cache[name]
        if not self._loaded:
            self._lazy_load()
        if not self.backbone_linked or self._agents_pkg is None:
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    self._load_error or "specialist agents backbone not linked"
                )
            return None
        try:
            mod = importlib.import_module(f"backbone_agents.agents.{name}")
        except (
            ImportError,
            AttributeError,
            RuntimeError,
            ValueError,
            TypeError,
            OSError,
        ) as exc:
            err = f"{type(exc).__name__}: {exc}"
            if not self._allow_fallback:
                raise AdapterUnavailableError(
                    f"Specialist agent '{name}' unavailable "
                    f"(strict mode): {err}"
                ) from exc
            return None
        self._cache[name] = mod
        return mod
