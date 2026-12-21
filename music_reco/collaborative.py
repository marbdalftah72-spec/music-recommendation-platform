"""Collaborative filtering over explicit 1-5 ratings."""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Dict, List, Tuple

from .models import Rating
from .utils import mean


class CollaborativeFilter:
    """User-based CF with cosine similarity over co-rated tracks."""

    def __init__(self):
        self.ratings: Dict[str, Dict[str, float]] = defaultdict(dict)  # user -> track -> score
        self._by_track: Dict[str, Dict[str, float]] = defaultdict(dict)

    def add_rating(self, rating: Rating) -> None:
        self.ratings[rating.user_id][rating.track_id] = float(rating.score)
        self._by_track[rating.track_id][rating.user_id] = float(rating.score)

    def add(self, user_id: str, track_id: str, score: float) -> None:
        self.add_rating(Rating(user_id, track_id, score))

    def user_mean(self, user_id: str) -> float:
        return mean(self.ratings.get(user_id, {}).values())

    def track_mean(self, track_id: str) -> float:
        return mean(self._by_track.get(track_id, {}).values())

    def rating_count(self) -> int:
        return sum(len(v) for v in self.ratings.values())

    def user_similarity(self, a: str, b: str) -> float:
        ra, rb = self.ratings.get(a, {}), self.ratings.get(b, {})
        common = set(ra) & set(rb)
        if not common:
            return 0.0
        ma, mb = mean(ra.values()), mean(rb.values())
        num = sum((ra[t] - ma) * (rb[t] - mb) for t in common)
        da = math.sqrt(sum((ra[t] - ma) ** 2 for t in common))
        db = math.sqrt(sum((rb[t] - mb) ** 2 for t in common))
        if da == 0 or db == 0:
            return 0.0
        return num / (da * db)

    def neighbours(self, user_id: str, k: int = 10) -> List[Tuple[str, float]]:
        sims = [(other, self.user_similarity(user_id, other))
                for other in self.ratings if other != user_id]
        sims = [(u, s) for u, s in sims if s > 0]
        return sorted(sims, key=lambda x: -x[1])[:k]

    def predict(self, user_id: str, track_id: str) -> float:
        """Predict a 1-5 rating; falls back to track/user/global means."""
        if track_id in self.ratings.get(user_id, {}):
            return self.ratings[user_id][track_id]
        base = self.user_mean(user_id)
        num = den = 0.0
        for other, sim in self.neighbours(user_id, k=20):
            if track_id in self.ratings.get(other, {}):
                num += sim * (self.ratings[other][track_id] - self.user_mean(other))
                den += abs(sim)
        if den == 0:
            if self._by_track.get(track_id):
                return self.track_mean(track_id)
            return base if base else 3.0
        return max(1.0, min(5.0, (base or 3.0) + num / den))

    def recommend(self, user_id: str, candidate_ids: List[str],
                  limit: int = 10) -> List[Tuple[str, float]]:
        rated = set(self.ratings.get(user_id, {}))
        scored = [(tid, self.predict(user_id, tid))
                  for tid in candidate_ids if tid not in rated]
        # Normalise predicted 1..5 to 0..1 for blending with other signals.
        scored = [(tid, (score - 1.0) / 4.0) for tid, score in scored]
        return sorted(scored, key=lambda x: -x[1])[:limit]

    def item_similarity(self, a: str, b: str) -> float:
        ra, rb = self._by_track.get(a, {}), self._by_track.get(b, {})
        common = set(ra) & set(rb)
        if not common:
            return 0.0
        num = sum(ra[u] * rb[u] for u in common)
        da = math.sqrt(sum(ra[u] ** 2 for u in common))
        db = math.sqrt(sum(rb[u] ** 2 for u in common))
        return num / (da * db) if da and db else 0.0
