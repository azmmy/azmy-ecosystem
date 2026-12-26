from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class InterfaceSessionConfig:
    ui_language: str = "en"  # "ar" | "en" | "es" | "fr" | "de" | ...
    internal_build_language: str = "en"  # preserved internally as canonical system build language
    rtl_enabled: bool | None = None
    custom_catalogs: dict[str, dict[str, str]] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class LocalizedUiView:
    ui_language: str
    internal_build_language: str
    direction: str  # "rtl" | "ltr"
    labels: dict[str, str]
    rendered_banner: str
    fallback_used: bool = False


class MultilingualInterfaceController:
    """Renders user-facing UI in the chosen language while keeping internal build language intact."""

    SYSTEM_BUILD_LANGUAGE = "en"
    RTL_LANGUAGES = ("ar", "fa", "ur", "he")

    BASE_CATALOGS: dict[str, dict[str, str]] = {
        "en": {
            "app_title": "Backbone System Interface",
            "status_ready": "System Ready",
            "status_cancelled": "Operation Cancelled",
            "run_action": "Run Task",
            "save_action": "Save Template",
        },
        "ar": {
            "app_title": "واجهة نظام باك بون",
            "status_ready": "النظام جاهز",
            "status_cancelled": "تم إلغاء العملية",
            "run_action": "تشغيل المهمة",
            "save_action": "حفظ التمبلت",
        },
        "es": {
            "app_title": "Interfaz del Sistema Backbone",
            "status_ready": "Sistema Listo",
            "status_cancelled": "Operación Cancelada",
            "run_action": "Ejecutar Tarea",
            "save_action": "Guardar Plantilla",
        },
        "fr": {
            "app_title": "Interface Système Backbone",
            "status_ready": "Système Prêt",
            "status_cancelled": "Opération Annulée",
            "run_action": "Exécuter la Tâche",
            "save_action": "Enregistrer le Modèle",
        },
        "de": {
            "app_title": "Backbone-Systemoberfläche",
            "status_ready": "System Bereit",
            "status_cancelled": "Vorgang Abgebrochen",
            "run_action": "Aufgabe Ausführen",
            "save_action": "Vorlage Speichern",
        },
    }

    @staticmethod
    def normalize_language_code(code: str) -> str:
        cleaned = code.strip().lower().replace("_", "-")
        if not cleaned:
            raise ValueError("language code cannot be empty")
        primary = cleaned.split("-", 1)[0]
        if not primary.isalpha() or not (2 <= len(primary) <= 8):
            raise ValueError(f"Invalid language code '{code}'")
        return primary

    def resolve_direction(self, lang: str, rtl_override: bool | None = None) -> str:
        if rtl_override is not None:
            return "rtl" if rtl_override else "ltr"
        return "rtl" if lang in self.RTL_LANGUAGES else "ltr"

    def build_view(self, config: InterfaceSessionConfig) -> LocalizedUiView:
        ui_lang = self.normalize_language_code(config.ui_language)
        internal_lang = self.normalize_language_code(
            config.internal_build_language or self.SYSTEM_BUILD_LANGUAGE
        )

        en_labels = dict(self.BASE_CATALOGS["en"])
        fallback_used = False

        if ui_lang in self.BASE_CATALOGS:
            merged = {**en_labels, **self.BASE_CATALOGS[ui_lang]}
        elif ui_lang in config.custom_catalogs:
            merged = {**en_labels, **config.custom_catalogs[ui_lang]}
        else:
            merged = en_labels
            fallback_used = True

        if ui_lang in config.custom_catalogs:
            merged = {**merged, **config.custom_catalogs[ui_lang]}

        direction = self.resolve_direction(ui_lang, config.rtl_enabled)
        banner = (
            f"[{ui_lang.upper()}:{direction.upper()}] {merged['app_title']} | "
            f"{merged['status_ready']} (core={internal_lang})"
        )

        return LocalizedUiView(
            ui_language=ui_lang,
            internal_build_language=internal_lang,
            direction=direction,
            labels=merged,
            rendered_banner=banner,
            fallback_used=fallback_used,
        )

    def translate_key(self, config: InterfaceSessionConfig, key: str) -> str:
        if not key or not key.strip():
            raise ValueError("label key cannot be empty")
        view = self.build_view(config)
        clean_key = key.strip()
        if clean_key in view.labels:
            return view.labels[clean_key]
        return clean_key
