"""Messaging Bus - واجهة رصد رسائل الوكلاء."""
from __future__ import annotations
import sys
from pathlib import Path
from typing import Dict, Any, List

sys.path.insert(0, str(Path.home() / "systems/backbone/src"))

class MessagingBus:
    """ناقل الرسائل بين الوكلاء - واجهة مُعرّضة من Backbone."""
    
    def __init__(self):
        self._backbone = None
        self._messages = []
        self._load()
    
    def _load(self):
        try:
            from backbone_agents.messaging import MessageBus as BackboneBus
            self._backbone = BackboneBus()
            print("📨 [Messaging] تم تحميل ناقل الرسائل")
        except ImportError:
            print("⚠️  [Messaging] Backbone messaging غير متاح - استخدام محاكاة")
    
    def send(self, from_agent: str, to_agent: str, content: str) -> Dict[str, Any]:
        """إرسال رسالة بين وكيلين."""
        if self._backbone:
            return self._backbone.send(from_agent, to_agent, content)
        msg = {"from": from_agent, "to": to_agent, "content": content, "status": "sent"}
        self._messages.append(msg)
        return {"success": True, **msg}
    
    def listen(self, agent: str) -> Dict[str, Any]:
        """الاستماع لرسائل وكيل معين."""
        if self._backbone:
            return {"messages": self._backbone.listen(agent)}
        return {"messages": [m for m in self._messages if m["to"] == agent]}
    
    def get_stats(self) -> Dict[str, Any]:
        return {"backbone_connected": bool(self._backbone), "messages_sent": len(self._messages)}
