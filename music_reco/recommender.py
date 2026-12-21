"""Recommendation strategies: content, popularity, hybrid, diversity."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from .catalog import Catalog
from .collaborative import CollaborativeFilter
from .errors import EmptyCatalogError
from .features import centroid, cosine_similarity, feature_vector, track_similarity
from .models import Track, User
from .utils import normalize_scores


@dataclass
class Recommendation:
    track: Track
    score: float
    reasons: List[str]

    def to_dict(self) -> dict:
        return {"track": self.track.to_dict(), "score": round(self.score, 4),
                "reasons": list(self.reasons)}


class Recommender:
    def __init__(self, catalog: Catalog, cf: Optional[CollaborativeFilter] = None):
        self.catalog = catalog
        self.cf = cf or CollaborativeFilter()

    # -- helpers -------------------------------------------------------
    def _excluded(self, user: Optional[User]) -> set:
        if not user:
            return set()
        return set(user.liked_track_ids) | set(user.disliked_track_ids)

    def _candidates(self, user: Optional[User]) -> List[Track]:
        if len(self.catalog) == 0:
            raise EmptyCatalogError("catalog is empty")
        excluded = self._excluded(user)
        tracks = [t for t in self.catalog.all() if t.id not in excluded]
        if user and user.disliked_genres:
            tracks = [t for t in tracks if t.genre not in user.disliked_genres]
        return tracks

    # -- strategies ----------------------------------------------------
    def popularity(self, user: Optional[User] = None, limit: int = 10) -> List[Recommendation]:
        tracks = sorted(self._candidates(user),
                        key=lambda t: (-t.popularity, t.title))[:limit]
        return [Recommendation(t, t.popularity, ["popular in the catalog"]) for t in tracks]

    def similar_to(self, track_id: str, limit: int = 10,
                   exclude_ids: Optional[set] = None) -> List[Recommendation]:
        seed = self.catalog.get(track_id)
        exclude = set(exclude_ids or set()) | {track_id}
        scored = [(t, track_similarity(seed, t)) for t in self.catalog.all()
                  if t.id not in exclude]
        scored.sort(key=lambda x: -x[1])
        return [Recommendation(t, s, [f"similar to '{seed.title}'"])
                for t, s in scored[:limit]]

    def content_based(self, user: User, limit: int = 10) -> List[Recommendation]:
        candidates = self._candidates(user)
        liked = [self.catalog.get(tid) for tid in user.liked_track_ids
                 if tid in self.catalog]
        if not liked:
            return self.cold_start(user, limit)
        center = centroid(liked)
        liked_genres = {t.genre for t in liked}
        liked_artists = {t.artist for t in liked}
        results = []
        for t in candidates:
            score = 0.7 * cosine_similarity(center, feature_vector(t))
            reasons = ["matches the sound of tracks you liked"]
            if t.genre in liked_genres:
                score += 0.15
                reasons.append(f"genre you enjoy: {t.genre}")
            if t.artist in liked_artists or t.artist in user.followed_artists:
                score += 0.10
                reasons.append(f"artist you follow/like: {t.artist}")
            if t.genre in user.favorite_genres:
                score += 0.05
                reasons.append("one of your favorite genres")
            results.append(Recommendation(t, min(1.0, score), reasons))
        results.sort(key=lambda r: -r.score)
        return results[:limit]

    def cold_start(self, user: User, limit: int = 10) -> List[Recommendation]:
        """For users with no likes: favorite genres + mood targets + popularity."""
        results = []
        for t in self._candidates(user):
            score = 0.45 * t.popularity
            reasons = ["popular pick to get you started"]
            if t.genre in user.favorite_genres:
                score += 0.35
                reasons.append(f"your favorite genre: {t.genre}")
            mood_fit = 1.0 - (abs(t.energy - user.target_energy)
                              + abs(t.valence - user.target_valence)) / 2.0
            score += 0.20 * mood_fit
            if mood_fit > 0.8:
                reasons.append("fits your energy/mood target")
            results.append(Recommendation(t, min(1.0, score), reasons))
        results.sort(key=lambda r: -r.score)
        return results[:limit]

    def collaborative(self, user: User, limit: int = 10) -> List[Recommendation]:
        candidates = self._candidates(user)
        scored = dict(self.cf.recommend(user.id, [t.id for t in candidates],
                                         limit=len(candidates)))
        results = [Recommendation(t, scored.get(t.id, 0.0),
                                  ["listeners with similar taste rated this highly"])
                   for t in candidates]
        results.sort(key=lambda r: -r.score)
        return results[:limit]

    def hybrid(self, user: User, limit: int = 10,
               weights: Optional[Dict[str, float]] = None) -> List[Recommendation]:
        weights = weights or {"content": 0.5, "collaborative": 0.3, "popularity": 0.2}
        total = sum(weights.values()) or 1.0
        weights = {k: v / total for k, v in weights.items()}
        pools = {
            "content": self.content_based(user, limit=len(self.catalog)),
            "collaborative": self.collaborative(user, limit=len(self.catalog)),
            "popularity": self.popularity(user, limit=len(self.catalog)),
        }
        combined: Dict[str, Recommendation] = {}
        for name, pool in pools.items():
            norm = normalize_scores({r.track.id: r.score for r in pool})
            for rec in pool:
                entry = combined.setdefault(
                    rec.track.id, Recommendation(rec.track, 0.0, []))
                entry.score += weights.get(name, 0.0) * norm.get(rec.track.id, 0.0)
                for reason in rec.reasons:
                    if reason not in entry.reasons:
                        entry.reasons.append(reason)
        results = sorted(combined.values(), key=lambda r: -r.score)
        return results[:limit]

    def diversify(self, recommendations: List[Recommendation], limit: int = 10,
                  diversity_weight: float = 0.3) -> List[Recommendation]:
        """Maximal-marginal-relevance reranking to avoid near-duplicates."""
        remaining = list(recommendations)
        selected: List[Recommendation] = []
        while remaining and len(selected) < limit:
            best, best_value = None, -1e9
            for rec in remaining:
                redundancy = max(
                    (track_similarity(rec.track, s.track) for s in selected),
                    default=0.0)
                value = (1 - diversity_weight) * rec.score - diversity_weight * redundancy
                if value > best_value:
                    best, best_value = rec, value
            selected.append(best)  # type: ignore[arg-type]
            remaining.remove(best)  # type: ignore[arg-type]
        return selected

    def recommend(self, user: User, limit: int = 10, strategy: str = "hybrid",
                  diversify: bool = False) -> List[Recommendation]:
        strategies = {
            "hybrid": lambda: self.hybrid(user, limit=max(limit * 3, limit)),
            "content": lambda: self.content_based(user, limit=max(limit * 3, limit)),
            "collaborative": lambda: self.collaborative(user, limit=max(limit * 3, limit)),
            "popularity": lambda: self.popularity(user, limit=max(limit * 3, limit)),
            "cold_start": lambda: self.cold_start(user, limit=max(limit * 3, limit)),
        }
        if strategy not in strategies:
            raise ValueError(f"unknown strategy: {strategy} "
                             f"(choose from {sorted(strategies)})")
        results = strategies[strategy]()
        if diversify:
            return self.diversify(results, limit=limit)
        return results[:limit]
