"""OpenTelemetry Integration — تتبع (tracing) لـ Backbone (v4.10).

يُوفّر:
- setup_telemetry(console): تهيئة TracerProvider.
- trace(operation, attrs): context manager يُسجّل span.

إذا لم يكن opentelemetry متاحاً، يعمل بـ no-op (آمن).
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Any, Generator

# محاولة استيراد OpenTelemetry
try:
    from opentelemetry import trace as otel_trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import (
        ConsoleSpanExporter,
        SimpleSpanProcessor,
    )
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
        InMemorySpanExporter,
    )
    _OTEL_AVAILABLE = True
except ImportError:
    _OTEL_AVAILABLE = False
    otel_trace = None
    TracerProvider = None
    ConsoleSpanExporter = None
    SimpleSpanProcessor = None


_tracer: Any = None
_exporter: Any = None  # InMemorySpanExporter
_initialized = False


def setup_telemetry(console: bool = True, service_name: str = "backbone", in_memory: bool = False) -> bool:
    """تهيئة TracerProvider.

    Args:
        console: إذا True، يُصدّر spans إلى console.
        service_name: اسم الخدمة في traces.

    Returns:
        True إذا نجح، False إذا opentelemetry غير متاح.
    """
    global _tracer, _initialized

    if not _OTEL_AVAILABLE:
        return False

    global _exporter
    provider = TracerProvider()
    if console:
        provider.add_span_processor(
            SimpleSpanProcessor(ConsoleSpanExporter())
        )
    if in_memory:
        _exporter = InMemorySpanExporter()
        provider.add_span_processor(SimpleSpanProcessor(_exporter))

    otel_trace.set_tracer_provider(provider)
    _tracer = otel_trace.get_tracer(service_name)
    _initialized = True
    return True


@contextmanager
def trace(operation: str, attrs: dict[str, Any] | None = None) -> Generator[Any, None, None]:
    """Context manager يُسجّل span.

    Args:
        operation: اسم العملية (e.g., "judge").
        attrs: سمات إضافية (e.g., {"model": "gemini-3.5-flash-lite"}).

    Yields:
        span (أو None إذا opentelemetry غير متاح).
    """
    if not _initialized or _tracer is None:
        # no-op
        yield None
        return

    with _tracer.start_as_current_span(operation) as span:
        if attrs:
            for k, v in attrs.items():
                span.set_attribute(k, v)
        yield span


def format_trace() -> str:
    """يُنسّق spans من InMemorySpanExporter كـ tree."""
    if _exporter is None:
        return "(لا spans — استخدم setup_telemetry(in_memory=True))"

    spans = _exporter.get_finished_spans()
    if not spans:
        return "(لا spans مكتملة)"

    lines = [f"📊 Trace ({len(spans)} spans)"]
    for span in spans:
        duration_ms = (span.end_time - span.start_time) / 1_000_000
        lines.append(f"└── {span.name} ({duration_ms:.0f}ms)")
        for k, v in (span.attributes or {}).items():
            lines.append(f"    ├── {k}: {v}")

    return "\n".join(lines)


__all__ = ["setup_telemetry", "trace", "format_trace", "_OTEL_AVAILABLE"]
