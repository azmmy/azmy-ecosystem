"""Isolated semantic cache for multi-agent kernels."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
import math
import re
import time
from typing import Any
import uuid

from .base import IsolationError

_ARABIC_DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u0640]")
_NON_WORD_RE = re.compile(r"[^\w\s]", re.UNICODE)


def _normalize_kernel(kernel: Any) -> str:
    value = getattr(kernel, "value", kernel)
    norm = str(value).strip()
    if not norm:
        raise ValueError("kernel must be a non-empty identifier")
    return norm


def _normalize_text(text: str) -> str:
    cleaned = _ARABIC_DIACRITICS_RE.sub("", text.strip().lower())
    cleaned = (
        cleaned.replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ة", "ه")
        .replace("ى", "ي")
    )
    cleaned = _NON_WORD_RE.sub(" ", cleaned)
    return " ".join(cleaned.split())


def _sparse_vectorize(text: str) -> dict[str, float]:
    norm = _normalize_text(text)
    if not norm:
        return {}

    weights: dict[str, float] = {}
    words = norm.split()
    for w in words:
        weights[f"w:{w}"] = weights.get(f"w:{w}", 0.0) + 2.0
        if len(w) >= 3:
            for i in range(len(w) - 2):
                gram = f"g:{w[i:i + 3]}"
                weights[gram] = weights.get(gram, 0.0) + 0.5

    mag = math.sqrt(sum(v * v for v in weights.values()))
    if mag == 0.0:
        return {}
    return {k: v / mag for k, v in weights.items()}


def _dense_to_sparse(vec: Sequence[float]) -> dict[str, float]:
    mag = math.sqrt(sum(float(v) * float(v) for v in vec))
    if mag == 0.0:
        return {}
    return {f"d:{i}": float(v) / mag for i, v in enumerate(vec)}


def _cosine_similarity(vec_a: dict[str, float], vec_b: dict[str, float]) -> float:
    if not vec_a or not vec_b:
        return 0.0
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    score = sum(v * vec_b.get(k, 0.0) for k, v in vec_a.items())
    return max(0.0, min(1.0, score))


@dataclass
class CacheEntry:
    """Single isolated semantic cache entry."""

    entry_id: str
    query: str
    value: Any
    owner_agent: str
    kernel: str
    allowed_agents: frozenset[str]
    allowed_kernels: frozenset[str]
    created_at: float
    ttl_seconds: float | None = None
    vector: dict[str, float] = field(default_factory=dict, repr=False)
    hits: int = 0

    def is_expired(self, now: float | None = None) -> bool:
        if self.ttl_seconds is None:
            return False
        current = time.monotonic() if now is None else now
        return (current - self.created_at) >= self.ttl_seconds


class SemanticCache:
    """Semantic cache with strict per-agent and per-kernel isolation."""

    def __init__(
        self,
        *,
        similarity_threshold: float = 0.75,
        default_ttl: float | None = None,
        max_entries: int = 1000,
        embedder: Callable[[str], Sequence[float]] | None = None,
    ) -> None:
        if not (0.0 < similarity_threshold <= 1.0):
            raise ValueError("similarity_threshold must be in (0.0, 1.0]")
        if default_ttl is not None and default_ttl <= 0:
            raise ValueError("default_ttl must be positive when provided")
        if max_entries <= 0:
            raise ValueError("max_entries must be greater than 0")

        self.similarity_threshold = similarity_threshold
        self.default_ttl = default_ttl
        self.max_entries = max_entries
        self._embedder = embedder
        self._entries: dict[str, CacheEntry] = {}
        self._hits = 0
        self._misses = 0
        self._blocked = 0

    def _encode(self, query: str) -> dict[str, float]:
        if self._embedder is not None:
            return _dense_to_sparse(self._embedder(query))
        return _sparse_vectorize(query)

    def _purge_expired(self) -> int:
        now = time.monotonic()
        expired_ids = [
            eid for eid, entry in self._entries.items() if entry.is_expired(now)
        ]
        for eid in expired_ids:
            del self._entries[eid]
        return len(expired_ids)

    def _is_authorized(self, entry: CacheEntry, agent_id: str, norm_kernel: str) -> bool:
        return agent_id in entry.allowed_agents and norm_kernel in entry.allowed_kernels

    def store(
        self,
        query: str,
        value: Any,
        *,
        agent_id: str,
        kernel: Any,
        allowed_agents: Iterable[str] | None = None,
        allowed_kernels: Iterable[str] | None = None,
        ttl_seconds: float | None = None,
    ) -> CacheEntry:
        if not query or not query.strip():
            raise ValueError("query must be non-empty")
        if not agent_id or not agent_id.strip():
            raise ValueError("agent_id must be non-empty")

        norm_kernel = _normalize_kernel(kernel)
        effective_ttl = self.default_ttl if ttl_seconds is None else ttl_seconds
        if effective_ttl is not None and effective_ttl <= 0:
            raise ValueError("ttl_seconds must be positive when provided")

        self._purge_expired()
        while len(self._entries) >= self.max_entries:
            oldest_id = next(iter(self._entries))
            del self._entries[oldest_id]

        agents_scope = {agent_id}
        if allowed_agents is not None:
            agents_scope.update(a for a in allowed_agents if a and a.strip())

        kernels_scope = {norm_kernel}
        if allowed_kernels is not None:
            kernels_scope.update(_normalize_kernel(k) for k in allowed_kernels)

        entry = CacheEntry(
            entry_id=uuid.uuid4().hex[:12],
            query=query,
            value=value,
            owner_agent=agent_id,
            kernel=norm_kernel,
            allowed_agents=frozenset(agents_scope),
            allowed_kernels=frozenset(kernels_scope),
            created_at=time.monotonic(),
            ttl_seconds=effective_ttl,
            vector=self._encode(query),
        )
        self._entries[entry.entry_id] = entry
        return entry

    def lookup(
        self,
        query: str,
        *,
        agent_id: str,
        kernel: Any,
        min_similarity: float | None = None,
        strict_isolation: bool = False,
    ) -> tuple[CacheEntry, float] | None:
        if not query or not query.strip():
            raise ValueError("query must be non-empty")
        if not agent_id or not agent_id.strip():
            raise ValueError("agent_id must be non-empty")

        norm_kernel = _normalize_kernel(kernel)
        threshold = self.similarity_threshold if min_similarity is None else min_similarity
        if not (0.0 < threshold <= 1.0):
            raise ValueError("min_similarity must be in (0.0, 1.0]")

        self._purge_expired()
        q_vec = self._encode(query)

        best_auth: tuple[CacheEntry, float] | None = None
        best_unauth: tuple[CacheEntry, float] | None = None

        for entry in self._entries.values():
            score = _cosine_similarity(q_vec, entry.vector)
            if score < threshold:
                continue
            if self._is_authorized(entry, agent_id, norm_kernel):
                if best_auth is None or score > best_auth[1]:
                    best_auth = (entry, score)
            else:
                if best_unauth is None or score > best_unauth[1]:
                    best_unauth = (entry, score)

        if best_unauth is not None and (best_auth is None or best_unauth[1] > best_auth[1]):
            self._blocked += 1
            if strict_isolation:
                raise IsolationError(
                    f"Agent '{agent_id}' in kernel '{norm_kernel}' is not authorized "
                    f"to access semantic cache entry '{best_unauth[0].entry_id}'"
                )

        if best_auth is not None:
            best_auth[0].hits += 1
            self._hits += 1
            return best_auth

        self._misses += 1
        return None

    def get_entry(self, entry_id: str, *, agent_id: str, kernel: Any) -> CacheEntry | None:
        self._purge_expired()
        entry = self._entries.get(entry_id)
        if entry is None:
            self._misses += 1
            return None

        norm_kernel = _normalize_kernel(kernel)
        if not self._is_authorized(entry, agent_id, norm_kernel):
            self._blocked += 1
            raise IsolationError(
                f"Agent '{agent_id}' in kernel '{norm_kernel}' is not authorized "
                f"to read cache entry '{entry_id}'"
            )

        entry.hits += 1
        self._hits += 1
        return entry

    def revoke_agent(self, agent_id: str) -> int:
        updated = 0
        for entry in self._entries.values():
            if agent_id in entry.allowed_agents:
                entry.allowed_agents = frozenset(a for a in entry.allowed_agents if a != agent_id)
                updated += 1
        return updated

    def invalidate_kernel(self, kernel: Any) -> int:
        norm_kernel = _normalize_kernel(kernel)
        to_delete = [eid for eid, e in self._entries.items() if e.kernel == norm_kernel]
        for eid in to_delete:
            del self._entries[eid]
        return len(to_delete)

    def stats(self) -> dict[str, int]:
        self._purge_expired()
        return {
            "entries": len(self._entries),
            "hits": self._hits,
            "misses": self._misses,
            "blocked": self._blocked,
        }
