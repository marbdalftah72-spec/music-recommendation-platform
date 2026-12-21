"""API-like facade: one object exposing the whole platform as dicts.

This mirrors what an HTTP layer would expose, without needing a server:
every method takes plain values/dicts and returns JSON-serialisable dicts.
"""
from __future__ import annotations

from typing import List, Optional

from .analytics import Analytics
from .catalog import Catalog
from .collaborative import CollaborativeFilter
from .models import ListeningEvent, Playlist, Rating, Track, User
from .persistence import export_state, load_state, save_state
from .playlist import PlaylistBuilder
from .recommender import Recommender
from .reporting import catalog_report, playlist_report, recommendation_report, user_report
from .search import autocomplete, search_tracks
from .users import UserRegistry
from .validation import validate_limit, validate_rating, validate_track_dict, validate_user_dict


class MusicPlatformAPI:
    def __init__(self, catalog: Optional[Catalog] = None):
        self.catalog = catalog or Catalog()
        self.users = UserRegistry()
        self.cf = CollaborativeFilter()
        self.analytics = Analytics(self.catalog)
        self.recommender = Recommender(self.catalog, self.cf)
        self.playlists = PlaylistBuilder(self.catalog, self.recommender)
        self._ratings: List[Rating] = []
        self._saved_playlists: dict[str, Playlist] = {}

    # -- catalog -------------------------------------------------------
    def add_track(self, data: dict) -> dict:
        track = Track.from_dict(validate_track_dict(data))
        self.catalog.add(track)
        return {"ok": True, "track": track.to_dict()}

    def get_track(self, track_id: str) -> dict:
        return {"ok": True, "track": self.catalog.get(track_id).to_dict()}

    def list_tracks(self, limit: int = 50, genre: Optional[str] = None) -> dict:
        tracks = self.catalog.by_genre(genre) if genre else self.catalog.all()
        tracks = tracks[:validate_limit(limit, 500)]
        return {"ok": True, "count": len(tracks),
                "tracks": [t.to_dict() for t in tracks]}

    def search(self, query: str, limit: int = 20) -> dict:
        results = search_tracks(self.catalog, query, validate_limit(limit))
        return {"ok": True, "query": query,
                "results": [{"track": t.to_dict(), "score": s} for t, s in results]}

    def autocomplete(self, prefix: str, limit: int = 10) -> dict:
        return {"ok": True, "suggestions": autocomplete(self.catalog, prefix, limit)}

    # -- users & feedback ---------------------------------------------
    def register_user(self, data: dict) -> dict:
        user = User.from_dict(validate_user_dict(data))
        self.users.register(user)
        return {"ok": True, "user": user.to_dict()}

    def get_user(self, user_id: str) -> dict:
        return {"ok": True, "user": self.users.get(user_id).to_dict()}

    def like(self, user_id: str, track_id: str) -> dict:
        self.catalog.get(track_id)
        return {"ok": True, "user": self.users.like(user_id, track_id).to_dict()}

    def dislike(self, user_id: str, track_id: str) -> dict:
        self.catalog.get(track_id)
        return {"ok": True, "user": self.users.dislike(user_id, track_id).to_dict()}

    def follow_artist(self, user_id: str, artist: str) -> dict:
        return {"ok": True, "user": self.users.follow_artist(user_id, artist).to_dict()}

    def rate(self, user_id: str, track_id: str, score: float,
             timestamp: float = 0.0) -> dict:
        self.users.get(user_id)
        self.catalog.get(track_id)
        rating = Rating(user_id, track_id, validate_rating(score), timestamp)
        self.cf.add_rating(rating)
        self._ratings.append(rating)
        return {"ok": True, "rating": rating.to_dict(),
                "predicted": round(self.cf.predict(user_id, track_id), 3)}

    def record_listen(self, user_id: str, track_id: str, seconds_played: float = 0.0,
                      completed: bool = False, skipped: bool = False,
                      context: str = "library", timestamp: float = 0.0) -> dict:
        self.users.get(user_id)
        self.catalog.get(track_id)
        event = ListeningEvent(user_id, track_id, timestamp, seconds_played,
                               completed, skipped, context)
        self.analytics.record(event)
        return {"ok": True, "event": event.to_dict()}

    # -- recommendations & playlists -----------------------------------
    def recommend(self, user_id: str, limit: int = 10, strategy: str = "hybrid",
                  diversify: bool = False) -> dict:
        user = self.users.get(user_id)
        recs = self.recommender.recommend(user, validate_limit(limit),
                                          strategy=strategy, diversify=diversify)
        return {"ok": True, "user_id": user_id, "strategy": strategy,
                "recommendations": [r.to_dict() for r in recs]}

    def similar(self, track_id: str, limit: int = 10) -> dict:
        recs = self.recommender.similar_to(track_id, validate_limit(limit))
        return {"ok": True, "seed": track_id,
                "recommendations": [r.to_dict() for r in recs]}

    def create_mood_playlist(self, mood: str, limit: int = 20, arc: str = "rise") -> dict:
        playlist = self.playlists.from_mood(mood, validate_limit(limit), arc)
        self._saved_playlists[playlist.id] = playlist
        return {"ok": True, "playlist": playlist.to_dict(),
                "duration_sec": self.playlists.playlist_duration_sec(playlist)}

    def create_user_playlist(self, user_id: str, limit: int = 20,
                             target_minutes: Optional[float] = None) -> dict:
        user = self.users.get(user_id)
        playlist = self.playlists.for_user(user, validate_limit(limit),
                                           target_minutes=target_minutes)
        self._saved_playlists[playlist.id] = playlist
        return {"ok": True, "playlist": playlist.to_dict(),
                "duration_sec": self.playlists.playlist_duration_sec(playlist)}

    def radio(self, track_id: str, limit: int = 20) -> dict:
        playlist = self.playlists.radio(track_id, validate_limit(limit))
        self._saved_playlists[playlist.id] = playlist
        return {"ok": True, "playlist": playlist.to_dict()}

    # -- stats, reports, persistence -----------------------------------
    def stats(self) -> dict:
        return {"ok": True, "catalog": self.analytics.catalog_summary(),
                "users": len(self.users), "ratings": self.cf.rating_count(),
                "events": len(self.analytics.events)}

    def user_stats(self, user_id: str) -> dict:
        self.users.get(user_id)
        return {"ok": True, "summary": self.analytics.user_summary(user_id)}

    def report(self, kind: str = "catalog", user_id: Optional[str] = None) -> dict:
        if kind == "catalog":
            text = catalog_report(self.catalog)
        elif kind == "user" and user_id:
            text = user_report(self.analytics, self.users.get(user_id))
        elif kind == "recommendations" and user_id:
            user = self.users.get(user_id)
            text = recommendation_report(user, self.recommender.recommend(user))
        elif kind == "playlist" and user_id and user_id in self._saved_playlists:
            text = playlist_report(self.catalog, self._saved_playlists[user_id])
        else:
            raise ValueError(f"unknown report kind: {kind}")
        return {"ok": True, "kind": kind, "report": text}

    def export(self) -> dict:
        return {"ok": True, "state": export_state(
            self.catalog, self.users, self._ratings, self.analytics.events)}

    def save(self, path: str) -> dict:
        save_state(path, self.catalog, self.users, self._ratings,
                   self.analytics.events)
        return {"ok": True, "path": path}

    def load(self, path: str) -> dict:
        state = load_state(path)
        self.catalog = state["catalog"]
        self.users = state["users"]
        self._ratings = state["ratings"]
        self.cf = CollaborativeFilter()
        for rating in self._ratings:
            self.cf.add_rating(rating)
        self.analytics = Analytics(self.catalog)
        self.analytics.events = state["events"]
        self.recommender = Recommender(self.catalog, self.cf)
        self.playlists = PlaylistBuilder(self.catalog, self.recommender)
        return {"ok": True, "path": path, "tracks": len(self.catalog),
                "users": len(self.users)}
