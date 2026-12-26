"""مصدر واحد للحقيقة — مسارات النظام.

Fallback chain آمن (لا فشل أبداً):
  1. BACKBONE_PROJECTS_DIR (متغير بيئة — تحكم المستخدم)
  2. ~/.backbone/projects/ (المسار الرسمي الجديد)
  3. ~/backbone-examples/ (توافق خلفي)
  4. يُنشأ ~/.backbone/projects/ تلقائياً (fallback أخير)
"""
from __future__ import annotations
import os
from pathlib import Path
from typing import Optional


def get_projects_dir(override: Optional[str] = None, create: bool = True) -> Path:
    """المجلد الذي يحتوي مشاريع المستخدم. لا يرفع استثناءً أبداً."""
    # 1. override صريح (من CLI arg)
    if override:
        p = Path(override).expanduser().resolve()
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p

    # 2. متغير بيئة
    env = os.environ.get("BACKBONE_PROJECTS_DIR")
    if env:
        p = Path(env).expanduser().resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    # 3. توافق خلفي (backbone-examples إن وُجد — الأولوية للمستخدم الحالي)
    legacy = Path.home() / "backbone-examples"
    if legacy.exists():
        return legacy

    # 4. المسار الرسمي الجديد
    official = Path.home() / ".backbone" / "projects"
    if official.exists():
        return official

    # 5. fallback: إنشاء الرسمي
    official.mkdir(parents=True, exist_ok=True)
    return official


def get_vault_dir() -> Path:
    """مجلد vault (مستندات النظام).

    ترتيب البحث (الأولوية للفوز):
      1. BACKBONE_VAULT_DIR (متغير بيئة — تحكم كامل للمستخدم)
      2. ~/systems/backbone-vault  (الموقع الرسمي بعد إعادة هيكلة 2026)
      3. ~/backbone-vault           (توافق خلفي)
      4. ~/.backbone/vault          (fallback — يُنشأ تلقائياً)
    """
    env = os.environ.get("BACKBONE_VAULT_DIR")
    if env:
        p = Path(env).expanduser().resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    home = Path.home()
    for cand in (
        home / "systems" / "backbone-vault",
        home / "backbone-vault",
    ):
        if cand.exists():
            return cand

    fallback = home / ".backbone" / "vault"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def get_cache_dir() -> Path:
    """مجلد التخزين المؤقت."""
    p = Path.home() / ".backbone" / "cache"
    p.mkdir(parents=True, exist_ok=True)
    return p


# ثوابت للتوافق الخلفي
PROJECTS_DIR = get_projects_dir()
VAULT_DIR = get_vault_dir()
CACHE_DIR = get_cache_dir()
