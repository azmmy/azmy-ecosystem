"""DigitalAssetIntakeAgent — يستقبل رسائل موقعة، ينظّم، يردّ."""
from __future__ import annotations
import base64
import binascii
from pathlib import Path
from typing import Any, Optional

from .bus import Envelope, SecureNegotiationBus
from .store import AssetStore


class DigitalAssetIntakeAgent:
    ACTION_SAVE = "save_asset"
    ACTION_TAG = "tag_asset"
    ACTION_QUERY = "query_asset"
    ACTION_DELETE = "delete_asset"

    def __init__(self, *, workspace: Path, secret: bytes,
                 bus: Optional[SecureNegotiationBus] = None):
        self.store = AssetStore(workspace)
        self.bus = bus or SecureNegotiationBus(secret)
        for action, handler in (
            (self.ACTION_SAVE,   self._on_save),
            (self.ACTION_TAG,    self._on_tag),
            (self.ACTION_QUERY,  self._on_query),
            (self.ACTION_DELETE, self._on_delete),
        ):
            self.bus.register(action, handler)

    # ── معالجات ─────────────────────────────────────────────
    def _on_save(self, env: Envelope) -> dict[str, Any]:
        p = env.payload
        try:
            if p.get("content_b64") is not None:
                raw_b64 = p["content_b64"]
                if not isinstance(raw_b64, (str, bytes, bytearray)):
                    return {
                        "ok": False,
                        "error": "invalid_base64",
                        "reply_to": env.id,
                    }
                try:
                    content = base64.b64decode(raw_b64, validate=True)
                except (binascii.Error, ValueError):
                    return {
                        "ok": False,
                        "error": "invalid_base64",
                        "reply_to": env.id,
                    }
            elif "content" in p:
                c = p["content"]
                content = c.encode("utf-8") if isinstance(c, str) else c
            else:
                return {
                    "ok": False,
                    "error": "missing_field:content",
                    "reply_to": env.id,
                }
            rec = self.store.save(
                name=p["name"], content=content,
                tags=p.get("tags") or [], mime=p.get("mime"))
            return {"ok": True, "asset": rec, "reply_to": env.id}
        except KeyError as e:
            return {
                "ok": False,
                "error": f"missing_field:{e.args[0]}",
                "reply_to": env.id,
            }
        except ValueError as e:
            return {"ok": False, "error": str(e), "reply_to": env.id}
        except Exception as e:
            return {
                "ok": False,
                "error": f"internal:{type(e).__name__}:{e}",
                "reply_to": env.id,
            }

    def _on_tag(self, env: Envelope) -> dict[str, Any]:
        try:
            aid = int(env.payload["asset_id"])
        except (KeyError, TypeError, ValueError):
            return {
                "ok": False,
                "error": "invalid_field:asset_id",
                "reply_to": env.id,
            }
        try:
            tags = self.store.add_tags(
                aid, list(env.payload.get("tags") or [])
            )
            return {
                "ok": True,
                "asset_id": aid,
                "tags": tags,
                "reply_to": env.id,
            }
        except KeyError as e:
            return {"ok": False, "error": str(e.args[0]), "reply_to": env.id}

    def _on_query(self, env: Envelope) -> dict[str, Any]:
        try:
            p = env.payload or {}
            rows = self.store.search(
                tag=p.get("tag"), category=p.get("category"),
                name_contains=p.get("name_contains"),
                limit=int(p.get("limit", 50)),
            )
            return {
                "ok": True,
                "results": rows,
                "count": len(rows),
                "reply_to": env.id,
            }
        except Exception as e:
            return {
                "ok": False,
                "error": f"internal:{type(e).__name__}:{e}",
                "reply_to": env.id,
            }

    def _on_delete(self, env: Envelope) -> dict[str, Any]:
        try:
            aid = int(env.payload["asset_id"])
        except (KeyError, TypeError, ValueError):
            return {
                "ok": False,
                "error": "invalid_field:asset_id",
                "reply_to": env.id,
            }
        if not self.store.delete(aid):
            return {
                "ok": False,
                "error": "asset_not_found",
                "reply_to": env.id,
            }
        return {"ok": True, "asset_id": aid, "reply_to": env.id}

    # ── واجهة مريحة (تمرّ عبر الناقل — تختبر المسار كاملاً) ──
    def save(self, name: str, content: bytes,
             tags: Optional[list[str]] = None,
             mime: Optional[str] = None) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "name": name,
            "content_b64": base64.b64encode(content).decode("ascii"),
        }
        if tags:
            payload["tags"] = list(tags)
        if mime:
            payload["mime"] = mime
        return self.bus.dispatch(self.bus.create(self.ACTION_SAVE, payload))

    def tag(self, asset_id: int, tags: list[str]) -> dict[str, Any]:
        return self.bus.dispatch(self.bus.create(
            self.ACTION_TAG, {"asset_id": asset_id, "tags": list(tags)}))

    def query(self, **kwargs: Any) -> dict[str, Any]:
        return self.bus.dispatch(self.bus.create(self.ACTION_QUERY, kwargs))

    def delete(self, asset_id: int) -> dict[str, Any]:
        return self.bus.dispatch(self.bus.create(
            self.ACTION_DELETE, {"asset_id": asset_id}))
