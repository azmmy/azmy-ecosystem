"""نظام تخزين مؤقت دلالي (Semantic Caching).

يستخدم تشابه النصوص (cosine similarity) لتحديد إذا كان الاستعلام
مشابهاً لاستعلام سابق، ويُرجع الإجابة المخزنة إذا تجاوز التشابه
الحد الأدنى (threshold).

لا يعتمد على مكتبات خارجية ثقيلة (مثل sentence-transformers) —
يستخدم TF-IDF بسيط + cosine similarity مدمج.
"""
from __future__ import annotations

import hashlib
import math
import re
import threading
import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class CacheEntry:
    """إدخال في الذاكرة المؤقتة."""
    key: str  # hash للاستعلام الأصلي
    query: str
    response: Any
    similarity_threshold: float
    created_at: float = field(default_factory=time.time)
    hits: int = 0
    last_hit: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "query": self.query[:100] + "..." if len(self.query) > 100 else self.query,
            "response_type": type(self.response).__name__,
            "created_at": self.created_at,
            "hits": self.hits,
            "last_hit": self.last_hit,
        }


class SimpleTokenizer:
    """محلل نصي بسيط (بدون تبعيات خارجية)."""
    
    # كلمات توقف عربية + إنجليزية
    STOP_WORDS = frozenset({
        "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
        "have", "has", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "can", "shall", "to", "of", "in", "for",
        "on", "with", "at", "by", "from", "as", "into", "through", "during",
        "before", "after", "above", "below", "between", "under", "again",
        "further", "then", "once", "and", "but", "or", "nor", "so", "yet",
        "both", "either", "neither", "not", "only", "own", "same", "than",
        "too", "very", "just", "because", "until", "while", "although",
        "though", "if", "unless", "whether", "that", "this", "these", "those",
        "it", "its", "he", "him", "his", "she", "her", "hers", "they", "them",
        "their", "theirs", "we", "us", "our", "ours", "you", "your", "yours",
        "i", "me", "my", "mine", "what", "which", "who", "whom", "whose",
        "where", "when", "why", "how", "all", "each", "every", "both", "few",
        "more", "most", "other", "some", "such", "no", "any",
        # عربية
        "في", "من", "على", "إلى", "عن", "مع", "هذا", "هذه", "ذلك", "تلك",
        "التي", "الذي", "هو", "هي", "هم", "هن", "أنا", "أنت", "أنتم",
        "نحن", "هو", "كان", "كانت", "يكون", "تكون", "أن", "إن", "لأن",
        "حتى", "إذا", "لو", "لكن", "لكنه", "أو", "و", "ف", "ثم", "بل",
    })
    
    @classmethod
    def tokenize(cls, text: str) -> List[str]:
        """تحويل النص إلى قائمة كلمات مُنقاة."""
        text = text.lower().strip()
        # إزالة التشكيل العربي والرموز
        text = re.sub(r'[^\w\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        words = text.split()
        return [w for w in words if w not in cls.STOP_WORDS and len(w) > 1]


class TFIDFVectorizer:
    """محول TF-IDF بسيط (بدون sklearn)."""
    
    def __init__(self):
        self._idf: Dict[str, float] = {}
        self._vocab: List[str] = []
        self._fitted = False
    
    def fit(self, documents: List[str]) -> "TFIDFVectorizer":
        """تدريب على مجموعة مستندات."""
        tokenized = [SimpleTokenizer.tokenize(doc) for doc in documents]
        
        # حساب IDF
        doc_freq: Counter = Counter()
        all_words: set = set()
        for tokens in tokenized:
            unique = set(tokens)
            doc_freq.update(unique)
            all_words.update(unique)
        
        self._vocab = sorted(all_words)
        n_docs = len(documents)
        self._idf = {
            word: math.log((n_docs + 1) / (doc_freq[word] + 1)) + 1
            for word in self._vocab
        }
        self._fitted = True
        return self
    
    def transform(self, document: str) -> List[float]:
        """تحويل مستند إلى متجه TF-IDF."""
        if not self._fitted:
            raise RuntimeError("Vectorizer not fitted. Call fit() first.")
        
        tokens = SimpleTokenizer.tokenize(document)
        tf = Counter(tokens)
        n_tokens = len(tokens) or 1
        
        vector = []
        for word in self._vocab:
            tf_val = tf.get(word, 0) / n_tokens
            idf_val = self._idf.get(word, 1.0)
            vector.append(tf_val * idf_val)
        
        return vector
    
    def fit_transform(self, documents: List[str]) -> List[List[float]]:
        self.fit(documents)
        return [self.transform(doc) for doc in documents]


def cosine_similarity(a: List[float], b: List[float]) -> float:
    """حساب تشابه جيب التمام بين متجهين."""
    if len(a) != len(b) or not a:
        return 0.0
    
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(x * x for x in b))
    
    if mag_a == 0 or mag_b == 0:
        return 0.0
    
    return dot / (mag_a * mag_b)


class SemanticCache:
    """ذاكرة مؤقتة دلالية.
    
    تحفظ الاستجابات وتُرجعها إذا كان الاستعلام الجديد مشابهاً
    لاستعلام سابق (حسب threshold).
    """
    
    def __init__(
        self,
        max_size: int = 1000,
        similarity_threshold: float = 0.85,
        ttl_seconds: float = 3600.0,
    ):
        self._max_size = max_size
        self._threshold = similarity_threshold
        self._ttl = ttl_seconds
        
        self._entries: Dict[str, CacheEntry] = {}
        self._vectorizer = TFIDFVectorizer()
        self._lock = threading.RLock()
        self._stats = {"hits": 0, "misses": 0, "evictions": 0}
    
    def _hash_query(self, query: str) -> str:
        """توليد hash للاستعلام."""
        return hashlib.sha256(query.encode("utf-8")).hexdigest()[:16]
    
    def _retrain_vectorizer(self) -> None:
        """إعادة تدريب vectorizer على كل الإدخالات."""
        if not self._entries:
            return
        queries = [e.query for e in self._entries.values()]
        try:
            self._vectorizer.fit(queries)
        except Exception:
            pass
    
    def get(self, query: str) -> Optional[Any]:
        """البحث عن إجابة مشابهة."""
        with self._lock:
            # 1. بحث عن تطابق تام (سريع)
            key = self._hash_query(query)
            if key in self._entries:
                entry = self._entries[key]
                if time.time() - entry.created_at < self._ttl:
                    entry.hits += 1
                    entry.last_hit = time.time()
                    self._stats["hits"] += 1
                    return entry.response
            
            # 2. بحث دلالي (أبطأ لكن أذكى)
            if len(self._entries) < 2:
                self._stats["misses"] += 1
                return None
            
            try:
                self._retrain_vectorizer()
                query_vec = self._vectorizer.transform(query)
                
                best_match: Optional[CacheEntry] = None
                best_score = 0.0
                
                for entry in self._entries.values():
                    if time.time() - entry.created_at >= self._ttl:
                        continue
                    entry_vec = self._vectorizer.transform(entry.query)
                    score = cosine_similarity(query_vec, entry_vec)
                    if score > best_score and score >= self._threshold:
                        best_score = score
                        best_match = entry
                
                if best_match is not None:
                    best_match.hits += 1
                    best_match.last_hit = time.time()
                    self._stats["hits"] += 1
                    return best_match.response
            except Exception:
                pass
            
            self._stats["misses"] += 1
            return None
    
    def put(self, query: str, response: Any) -> None:
        """حفظ استجابة جديدة."""
        with self._lock:
            key = self._hash_query(query)
            
            # إذا كان المفتاح موجوداً، حدّثه
            if key in self._entries:
                self._entries[key].response = response
                self._entries[key].created_at = time.time()
                return
            
            # إخراج القديم إذا تجاوزنا الحد
            if len(self._entries) >= self._max_size:
                self._evict_one()
            
            self._entries[key] = CacheEntry(
                key=key,
                query=query,
                response=response,
                similarity_threshold=self._threshold,
            )
    
    def _evict_one(self) -> None:
        """حذف أقل إدخال استخداماً (LFU)."""
        if not self._entries:
            return
        
        victim = min(
            self._entries.values(),
            key=lambda e: (e.hits, e.created_at)
        )
        del self._entries[victim.key]
        self._stats["evictions"] += 1
    
    def clear(self) -> None:
        """مسح كل الذاكرة."""
        with self._lock:
            self._entries.clear()
            self._stats = {"hits": 0, "misses": 0, "evictions": 0}
    
    def stats(self) -> Dict[str, Any]:
        """إحصائيات الذاكرة."""
        with self._lock:
            total = self._stats["hits"] + self._stats["misses"]
            hit_rate = (self._stats["hits"] / total * 100) if total > 0 else 0.0
            return {
                "size": len(self._entries),
                "max_size": self._max_size,
                "hits": self._stats["hits"],
                "misses": self._stats["misses"],
                "hit_rate": round(hit_rate, 2),
                "evictions": self._stats["evictions"],
                "ttl_seconds": self._ttl,
                "similarity_threshold": self._threshold,
            }
    
    def entries(self) -> List[Dict[str, Any]]:
        """قائمة بالإدخالات (للتصحيح)."""
        with self._lock:
            return [e.to_dict() for e in self._entries.values()]


# Singleton
_global_cache: Optional[SemanticCache] = None

def get_semantic_cache() -> SemanticCache:
    global _global_cache
    if _global_cache is None:
        _global_cache = SemanticCache()
    return _global_cache
