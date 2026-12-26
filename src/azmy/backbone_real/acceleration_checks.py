"""Linter checks for Edge Vision Acceleration — v8.0.

Checks:
- check_acceleration_backend: backend must be CPU, NNAPI, or XNNPACK.
- check_zero_copy: zero_copy must be True for vision contracts.
"""
from __future__ import annotations


VALID_BACKENDS = {"CPU", "NNAPI", "XNNPACK"}


def check_acceleration_backend(project: dict) -> tuple[bool, str]:
    """Ensure acceleration.backend is valid."""
    acc = project.get("acceleration")
    if not acc:
        return True, "تخطي (لا تسريع مطلوب)"
    backend = acc.get("backend", "CPU")
    if backend not in VALID_BACKENDS:
        return False, f"backend غير صالح: {backend} (المتاح: {VALID_BACKENDS})"
    return True, f"backend: {backend}"


def check_zero_copy(project: dict) -> tuple[bool, str]:
    """Ensure zero_copy is enabled for vision contracts."""
    acc = project.get("acceleration")
    if not acc:
        return True, "تخطي (لا تسريع مطلوب)"
    if not acc.get("zero_copy"):
        return False, "zero_copy مفقود (مطلوب للمعالجة البصرية)"
    return True, "zero_copy: مفعّل"
