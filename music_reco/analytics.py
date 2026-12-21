"""Listening analytics and catalog statistics."""
from __future__ import annotations

from collections import Counter, defaultdict
from typing import Dict, List, Optional

from .catalog import Catalog
from .features import mood_label
from .models import ListeningEvent
from .utils import mean


class Analytics:
    def __init__(self, catalog: Catalog):
        self.catalog = catalog
        self.events: List[ListeningEvent] = []

    def record(self, event: ListeningEvent) -> ListeningEvent:
        self.events.append(event)
        return event

    def events_for(self, user_id: str) -> List[ListeningEvent]:
        return [e for e in self.events if e.user_id == user_id]

    def total_listening_sec(self, user_id: Optional[str] = None) -> float:
        events = self.events_for(user_id) if user_id else self.events
        return sum(e.seconds_played for e in events)

    def skip_rate(self, user_id: Optional[str] = None) -> float:
        events = self.events_for(user_id) if user_id else self.events
        if not events:
            return 0.0
        return sum(1 for e in events if e.skipped) / len(events)

    def completion_rate(self, user_id: Optional[str] = None) -> float:
        events = self.events_for(user_id) if user_id else self.events
        if not events:
            return 0.0
        return sum(1 for e in events if e.completed) / len(events)

    def top_tracks(self, user_id: Optional[str] = None, limit: int = 10):
        events = self.events_for(user_id) if user_id else self.events
        counts = Counter(e.track_id for e in events if not e.skipped)
        return counts.most_common(limit)

    def top_genres(self, user_id: Optional[str] = None, limit: int = 10):
        events = self.events_for(user_id) if user_id else self.events
        counts: Counter = Counter()
        for e in events:
            if e.track_id in self.catalog and not e.skipped:
                counts[self.catalog.get(e.track_id).genre] += 1
        return counts.most_common(limit)

    def top_artists(self, user_id: Optional[str] = None, limit: int = 10):
        events = self.events_for(user_id) if user_id else self.events
        counts: Counter = Counter()
        for e in events:
            if e.track_id in self.catalog and not e.skipped:
                counts[self.catalog.get(e.track_id).artist] += 1
        return counts.most_common(limit)

    def listening_by_context(self, user_id: Optional[str] = None) -> Dict[str, int]:
        events = self.events_for(user_id) if user_id else self.events
        return dict(Counter(e.context for e in events))

    def daily_trend(self, user_id: Optional[str] = None) -> Dict[int, int]:
        """Plays per day bucket (timestamp // 86400)."""
        events = self.events_for(user_id) if user_id else self.events
        buckets: Dict[int, int] = defaultdict(int)
        for e in events:
            buckets[int(e.timestamp // 86400)] += 1
        return dict(sorted(buckets.items()))

    def user_summary(self, user_id: str) -> dict:
        return {
            "user_id": user_id,
            "plays": len(self.events_for(user_id)),
            "listening_sec": round(self.total_listening_sec(user_id), 1),
            "skip_rate": round(self.skip_rate(user_id), 4),
            "completion_rate": round(self.completion_rate(user_id), 4),
            "top_genres": self.top_genres(user_id, 5),
            "top_artists": self.top_artists(user_id, 5),
            "contexts": self.listening_by_context(user_id),
        }

    def catalog_summary(self) -> dict:
        tracks = self.catalog.all()
        return {
            "track_count": len(tracks),
            "artist_count": len(self.catalog.artists()),
            "genre_count": len(self.catalog.genres()),
            "total_duration_sec": round(self.catalog.total_duration_sec(), 1),
            "avg_energy": round(mean([t.energy for t in tracks]), 4),
            "avg_valence": round(mean([t.valence for t in tracks]), 4),
            "avg_popularity": round(mean([t.popularity for t in tracks]), 4),
            "genres": dict(self.catalog.genres().most_common()),
            "moods": dict(Counter(mood_label(t) for t in tracks)),
            "year_range": [min((t.year for t in tracks), default=0),
                           max((t.year for t in tracks), default=0)],
        }
