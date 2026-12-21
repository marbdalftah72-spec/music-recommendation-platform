"""Playlist generation: mood/activity presets and energy sequencing."""
from __future__ import annotations

from typing import List, Optional

from .catalog import Catalog
from .models import Playlist, Track, User
from .recommender import Recommender
from .utils import slugify

MOOD_PRESETS = {
    "workout": {"min_energy": 0.7, "min_valence": 0.4},
    "focus": {"max_energy": 0.55, "min_acousticness": 0.4},
    "chill": {"max_energy": 0.5, "min_valence": 0.45},
    "party": {"min_energy": 0.65, "min_danceability": 0.65},
    "sleep": {"max_energy": 0.35, "min_acousticness": 0.55},
    "happy": {"min_valence": 0.7},
    "melancholy": {"max_valence": 0.4, "max_energy": 0.6},
}


def _matches(track: Track, preset: dict) -> bool:
    checks = {
        "min_energy": track.energy >= preset.get("min_energy", 0),
        "max_energy": track.energy <= preset.get("max_energy", 1),
        "min_valence": track.valence >= preset.get("min_valence", 0),
        "max_valence": track.valence <= preset.get("max_valence", 1),
        "min_danceability": track.danceability >= preset.get("min_danceability", 0),
        "min_acousticness": track.acousticness >= preset.get("min_acousticness", 0),
    }
    return all(checks[k] for k in preset)


def mood_tracks(catalog: Catalog, mood: str, limit: int = 20) -> List[Track]:
    if mood not in MOOD_PRESETS:
        raise ValueError(f"unknown mood: {mood} (choose from {sorted(MOOD_PRESETS)})")
    tracks = [t for t in catalog.all() if _matches(t, MOOD_PRESETS[mood])]
    tracks.sort(key=lambda t: -t.popularity)
    return tracks[:limit]


def sequence_energy(tracks: List[Track], arc: str = "rise") -> List[Track]:
    """Order tracks along an energy arc: rise, fall, peak, valley, flat."""
    ordered = sorted(tracks, key=lambda t: t.energy)
    if arc == "rise":
        return ordered
    if arc == "fall":
        return list(reversed(ordered))
    if arc == "flat":
        return list(tracks)
    if arc in ("peak", "valley"):
        # Interleave low/high so energy peaks (or dips) in the middle.
        low = ordered[::2]
        high = ordered[1::2]
        if arc == "peak":
            return low + list(reversed(high))
        return high + list(reversed(low))
    raise ValueError(f"unknown arc: {arc}")


def fill_duration(tracks: List[Track], target_sec: float) -> List[Track]:
    """Greedily take tracks until the target duration is reached."""
    chosen, total = [], 0.0
    for track in tracks:
        if total >= target_sec:
            break
        chosen.append(track)
        total += track.duration_sec
    return chosen


class PlaylistBuilder:
    def __init__(self, catalog: Catalog, recommender: Optional[Recommender] = None):
        self.catalog = catalog
        self.recommender = recommender or Recommender(catalog)

    def from_mood(self, mood: str, limit: int = 20, arc: str = "rise",
                  name: Optional[str] = None) -> Playlist:
        tracks = sequence_energy(mood_tracks(self.catalog, mood, limit), arc)
        return Playlist(id=f"mood-{slugify(mood)}", name=name or f"{mood.title()} Mix",
                        track_ids=[t.id for t in tracks],
                        description=f"Generated {mood} playlist ({arc} energy arc)")

    def for_user(self, user: User, limit: int = 20, arc: str = "peak",
                 target_minutes: Optional[float] = None) -> Playlist:
        recs = self.recommender.recommend(user, limit=max(limit * 2, limit),
                                          strategy="hybrid", diversify=True)
        tracks = [r.track for r in recs]
        if target_minutes:
            tracks = fill_duration(tracks, target_minutes * 60)
        else:
            tracks = tracks[:limit]
        tracks = sequence_energy(tracks, arc)
        return Playlist(id=f"for-{slugify(user.id)}", name=f"Made for {user.name}",
                        track_ids=[t.id for t in tracks], owner_id=user.id,
                        description="Personalised hybrid recommendations")

    def radio(self, seed_track_id: str, limit: int = 20) -> Playlist:
        seed = self.catalog.get(seed_track_id)
        similar = self.recommender.similar_to(seed_track_id, limit=limit - 1)
        ids = [seed.id] + [r.track.id for r in similar]
        return Playlist(id=f"radio-{slugify(seed_track_id)}",
                        name=f"{seed.title} Radio", track_ids=ids,
                        description=f"Tracks similar to {seed.title} by {seed.artist}")

    def playlist_duration_sec(self, playlist: Playlist) -> float:
        return sum(self.catalog.get(tid).duration_sec
                   for tid in playlist.track_ids if tid in self.catalog)
