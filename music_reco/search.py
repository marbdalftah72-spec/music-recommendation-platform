"""Text search with token, prefix and fuzzy matching."""
from __future__ import annotations

import re
from typing import List, Tuple

from .catalog import Catalog
from .models import Track


def tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", str(text).lower())


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (0 if ca == cb else 1)))
        prev = cur
    return prev[-1]


def _field_score(query_tokens: List[str], text: str, weight: float) -> float:
    tokens = tokenize(text)
    score = 0.0
    for q in query_tokens:
        best = 0.0
        for tok in tokens:
            if tok == q:
                best = max(best, 1.0)
            elif tok.startswith(q) or q.startswith(tok):
                best = max(best, 0.7)
            elif len(q) >= 4 and levenshtein(q, tok) <= 1:
                best = max(best, 0.5)
        score += best * weight
    return score


def search_tracks(catalog: Catalog, query: str, limit: int = 20) -> List[Tuple[Track, float]]:
    query_tokens = tokenize(query)
    if not query_tokens:
        return []
    scored = []
    for track in catalog.all():
        score = (_field_score(query_tokens, track.title, 3.0)
                 + _field_score(query_tokens, track.artist, 2.0)
                 + _field_score(query_tokens, track.album, 1.0)
                 + _field_score(query_tokens, track.genre, 1.0)
                 + _field_score(query_tokens, " ".join(track.tags), 1.5))
        if score > 0:
            scored.append((track, round(score + 0.1 * track.popularity, 4)))
    scored.sort(key=lambda x: (-x[1], x[0].title))
    return scored[:limit]


def autocomplete(catalog: Catalog, prefix: str, limit: int = 10) -> List[str]:
    prefix = prefix.strip().lower()
    if not prefix:
        return []
    suggestions = set()
    for track in catalog.all():
        for value in (track.title, track.artist, track.album, track.genre):
            if value.lower().startswith(prefix):
                suggestions.add(value)
    return sorted(suggestions)[:limit]
