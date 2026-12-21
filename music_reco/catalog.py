"""In-memory track catalog with filtering and aggregation."""
from __future__ import annotations

from collections import Counter
from typing import Dict, Iterable, List, Optional

from .errors import DuplicateError, NotFoundError
from .models import Track


class Catalog:
    def __init__(self, tracks: Optional[Iterable[Track]] = None):
        self._tracks: Dict[str, Track] = {}
        for track in tracks or []:
            self.add(track)

    def __len__(self) -> int:
        return len(self._tracks)

    def __contains__(self, track_id: str) -> bool:
        return track_id in self._tracks

    def add(self, track: Track, replace: bool = False) -> Track:
        if track.id in self._tracks and not replace:
            raise DuplicateError(f"track already exists: {track.id}")
        self._tracks[track.id] = track
        return track

    def get(self, track_id: str) -> Track:
        try:
            return self._tracks[track_id]
        except KeyError:
            raise NotFoundError(f"track not found: {track_id}")

    def remove(self, track_id: str) -> Track:
        track = self.get(track_id)
        del self._tracks[track_id]
        return track

    def all(self) -> List[Track]:
        return list(self._tracks.values())

    def ids(self) -> List[str]:
        return list(self._tracks.keys())

    def by_genre(self, genre: str) -> List[Track]:
        g = genre.strip().lower()
        return [t for t in self.all() if t.genre == g]

    def by_artist(self, artist: str) -> List[Track]:
        a = artist.strip().lower()
        return [t for t in self.all() if t.artist.lower() == a]

    def by_tag(self, tag: str) -> List[Track]:
        tag = tag.strip().lower()
        return [t for t in self.all() if tag in t.tags]

    def filter(self, genre=None, min_energy=None, max_energy=None,
               min_valence=None, min_popularity=None, year_from=None,
               year_to=None, language=None) -> List[Track]:
        out = []
        for t in self.all():
            if genre and t.genre != genre.lower():
                continue
            if min_energy is not None and t.energy < min_energy:
                continue
            if max_energy is not None and t.energy > max_energy:
                continue
            if min_valence is not None and t.valence < min_valence:
                continue
            if min_popularity is not None and t.popularity < min_popularity:
                continue
            if year_from is not None and t.year < year_from:
                continue
            if year_to is not None and t.year > year_to:
                continue
            if language and t.language != language:
                continue
            out.append(t)
        return out

    def genres(self) -> Counter:
        return Counter(t.genre for t in self.all())

    def artists(self) -> Counter:
        return Counter(t.artist for t in self.all())

    def top_popular(self, limit: int = 10) -> List[Track]:
        return sorted(self.all(), key=lambda t: (-t.popularity, t.title))[:limit]

    def total_duration_sec(self) -> float:
        return sum(t.duration_sec for t in self.all())
