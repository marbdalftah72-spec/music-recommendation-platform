"""Audio-feature vectors and similarity measures."""
from __future__ import annotations

import math
from typing import List, Sequence

from .models import Track

FEATURE_NAMES = ("energy", "danceability", "valence", "acousticness", "tempo_norm", "popularity")


def feature_vector(track: Track) -> List[float]:
    """Map a track to a fixed-length numeric vector in [0,1]^6."""
    tempo_norm = min(1.0, max(0.0, (track.tempo_bpm - 40.0) / 160.0))
    return [track.energy, track.danceability, track.valence,
            track.acousticness, tempo_norm, track.popularity]


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b):
        raise ValueError("vectors must have equal length")
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def euclidean_distance(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b):
        raise ValueError("vectors must have equal length")
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def track_similarity(a: Track, b: Track) -> float:
    """Blend audio-feature cosine with genre/tag/artist affinity."""
    score = 0.65 * cosine_similarity(feature_vector(a), feature_vector(b))
    if a.genre == b.genre:
        score += 0.15
    if a.artist == b.artist:
        score += 0.10
    tags_a, tags_b = set(a.tags), set(b.tags)
    if tags_a or tags_b:
        union = tags_a | tags_b
        score += 0.10 * (len(tags_a & tags_b) / len(union) if union else 0.0)
    return min(1.0, score)


def centroid(tracks: Sequence[Track]) -> List[float]:
    if not tracks:
        return [0.0] * len(FEATURE_NAMES)
    vectors = [feature_vector(t) for t in tracks]
    return [sum(v[i] for v in vectors) / len(vectors) for i in range(len(FEATURE_NAMES))]


def mood_label(track: Track) -> str:
    if track.energy >= 0.7 and track.valence >= 0.6:
        return "euphoric"
    if track.energy >= 0.7:
        return "intense"
    if track.valence >= 0.65:
        return "uplifting"
    if track.valence <= 0.35 and track.energy <= 0.45:
        return "melancholic"
    if track.acousticness >= 0.7:
        return "intimate"
    return "balanced"
