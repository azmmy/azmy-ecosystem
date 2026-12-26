"""Split long text into bounded chunks. stdlib only."""
from typing import List


def chunk_text(text: str, max_chars: int, min_chars: int = 50) -> List[str]:
    if max_chars < 2 * min_chars:
        raise ValueError("max_chars must be >= 2 * min_chars")
    chunks: List[str] = []
    cur = ""
    for word in text.split():
        while len(word) > max_chars:
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.append(word[:max_chars])
            word = word[max_chars:]
        if not word:
            continue
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= max_chars:
            cur += " " + word
        else:
            chunks.append(cur)
            cur = word
    if cur:
        chunks.append(cur)
    if len(chunks) > 1 and len(chunks[-1]) < min_chars:
        merged = chunks[-2] + " " + chunks[-1]
        if len(merged) <= max_chars:
            chunks[-2:] = [merged]
        else:
            mid = len(merged) // 2
            i = merged.rfind(" ", 0, mid + 1)
            if i <= 0:
                i = merged.find(" ", mid)
            chunks[-2:] = [merged[:i], merged[i + 1:]]
    return chunks
