"""GitHub Delegation - واجهة التفويض عبر GitHub Issues."""
from __future__ import annotations
import sys
import json
import urllib.request
from pathlib import Path
from typing import Dict, Any

sys.path.insert(0, str(Path.home() / "systems/backbone/src"))

class GitHubDelegation:
    """التفويض عبر GitHub Issues - واجهة مُعرّضة من Backbone."""
    
    def __init__(self, repo: str = "azmmy/azmy-ecosystem", token: str = None):
        self._repo = repo
        self._token = token
        self._backbone = None
        self._load()
    
    def _load(self):
        try:
            from backbone_agents.delegation import GitHubDelegator as BackboneDelegator
            self._backbone = BackboneDelegator()
            print("🔗 [Delegation] تم تحميل التفويض عبر GitHub")
        except ImportError:
            print("⚠️  [Delegation] Backbone delegation غير متاح - استخدام محاكاة")
    
    def create_issue(self, title: str, body: str, labels: list = None) -> Dict[str, Any]:
        """إنشاء Issue للتفويض."""
        if self._backbone:
            return self._backbone.create_issue(title, body, labels)
        return {"success": True, "title": title, "status": "created", "labels": labels or []}
    
    def list_issues(self, state: str = "open") -> Dict[str, Any]:
        """سرد الـ Issues."""
        if self._backbone:
            return {"issues": self._backbone.list_issues(state)}
        return {"issues": [], "state": state}
    
    def get_stats(self) -> Dict[str, Any]:
        return {"backbone_connected": bool(self._backbone), "repo": self._repo}
