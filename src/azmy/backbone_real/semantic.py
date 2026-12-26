"""Semantic Similarity Checker using Gemini (v6.6.0 — D10, Rule 86).

Network is OFF by default. To enable Gemini, set BOTH:
  - GOOGLE_API_KEY=<key>
  - BACKBONE_ENABLE_SEMANTIC=1

When disabled: returns -1.0 (sentinel "unavailable"), no network touched.
Philosophy (Rule 86): the brain does not silently probe the network.
"""
from __future__ import annotations
import os
import json
import math


def cosine_similarity(text1: str, text2: str) -> float:
    """Compute semantic similarity between two texts using Gemini.

    Rule 86 / D10: network is OFF by default. Requires explicit opt-in:
      - BACKBONE_ENABLE_SEMANTIC=1  (first gate)
      - GOOGLE_API_KEY=<key>         (second gate)

    Returns:
        float: similarity 0.0..1.0.
        Returns -1.0 if disabled, key missing, or any error.
    """
    # Gate 1: explicit opt-in (Rule 86)
    if os.getenv("BACKBONE_ENABLE_SEMANTIC") != "1":
        return -1.0

    # Gate 2: API key
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return -1.0

    import requests
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
    headers = {"Content-Type": "application/json; charset=utf-8", "x-goog-api-key": api_key}

    prompt = f"""Compare the meaning of these two texts and give a similarity score from 0.0 to 1.0 (0.0 = completely different, 1.0 = identical meaning).
Text 1: "{text1}"
Text 2: "{text2}"
Return ONLY the number (e.g., 0.85)."""

    payload = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    try:
        r = requests.post(url, data=body, headers=headers, timeout=10)
        r.raise_for_status()
        data = r.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        import re
        match = re.search(r"([0-9]*\.?[0-9]+)", text)
        if match:
            return min(1.0, max(0.0, float(match.group(1))))
        return -1.0
    except Exception:
        return -1.0
