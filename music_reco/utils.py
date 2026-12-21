"""Small shared utilities (stdlib only)."""
from __future__ import annotations

import re
from typing import Iterable, List, Sequence, TypeVar

T = TypeVar("T")


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, float(value)))


def slugify(text: str) -> str:
    text = re.sub(r"[^a-z0-9]+", "-", str(text).strip().lower())
    return text.strip("-") or "untitled"


def format_duration(seconds: float) -> str:
    seconds = int(round(max(0, seconds)))
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def chunk(items: Sequence[T], size: int) -> List[List[T]]:
    if size <= 0:
        raise ValueError("size must be positive")
    return [list(items[i:i + size]) for i in range(0, len(items), size)]


def weighted_average(pairs: Iterable[tuple[float, float]]) -> float:
    total = 0.0
    weight_sum = 0.0
    for value, weight in pairs:
        if weight < 0:
            raise ValueError("weights must be non-negative")
        total += value * weight
        weight_sum += weight
    return total / weight_sum if weight_sum else 0.0


def mean(values: Iterable[float]) -> float:
    vals = list(values)
    return sum(vals) / len(vals) if vals else 0.0


def normalize_scores(scores: dict[str, float]) -> dict[str, float]:
    if not scores:
        return {}
    lo, hi = min(scores.values()), max(scores.values())
    if hi == lo:
        return {k: 1.0 for k in scores}
    return {k: (v - lo) / (hi - lo) for k, v in scores.items()}


def dedupe_preserve_order(items: Iterable[T]) -> List[T]:
    seen = set()
    out: List[T] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out
