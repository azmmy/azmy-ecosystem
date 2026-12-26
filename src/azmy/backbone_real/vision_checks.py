"""Linter checks for Vision-Specific contracts — v8.4.

Checks:
- check_model_path: model_path exists (for .tflite).
- check_tensor_shapes: input/output shapes are compatible.
"""
from __future__ import annotations
from pathlib import Path


def check_model_path(project: dict, project_dir: Path = None) -> tuple[bool, str]:
    """Ensure model_path exists if specified."""
    # ابحث عن model_path في sensors أو acceleration
    sensors = project.get("sensors") or {}
    model_path = sensors.get("model_path")
    if not model_path:
        return True, "تخطي (لا model_path)"
    if project_dir is None:
        return True, "تخطي (لا مجلد)"
    full_path = project_dir / model_path
    if not full_path.is_file():
        return False, f"model_path غير موجود: {full_path}"
    return True, f"model_path: {model_path}"


def check_tensor_shapes(project: dict) -> tuple[bool, str]:
    """Ensure input/output tensor shapes are specified and compatible."""
    acceleration = project.get("acceleration") or {}
    input_shape = acceleration.get("input_shape")
    output_shape = acceleration.get("output_shape")
    if not input_shape and not output_shape:
        return True, "تخطي (لا tensor shapes)"
    if not input_shape:
        return False, "input_shape مفقود (مطلوب مع output_shape)"
    if not output_shape:
        return False, "output_shape مفقود (مطلوب مع input_shape)"
    if len(input_shape) != len(output_shape):
        return False, f"input_shape ({input_shape}) و output_shape ({output_shape}) غير متوافقين"
    return True, f"input: {input_shape}, output: {output_shape}"
