"""Core domain models: tracks, users, ratings, events, playlists."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import List

from .errors import ValidationError
from .utils import clamp


def _require_non_empty(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} must be a non-empty string")
    return value.strip()


def _unit(value: float, name: str) -> float:
    v = float(value)
    if not 0.0 <= v <= 1.0:
        raise ValidationError(f"{name} must be between 0 and 1, got {value}")
    return v


@dataclass
class Track:
    id: str
    title: str
    artist: str
    album: str = ""
    genre: str = "unknown"
    tags: List[str] = field(default_factory=list)
    duration_sec: float = 180.0
    tempo_bpm: float = 100.0
    energy: float = 0.5
    danceability: float = 0.5
    valence: float = 0.5          # musical positiveness
    acousticness: float = 0.5
    popularity: float = 0.5       # 0..1
    year: int = 2020
    language: str = "en"

    def __post_init__(self):
        self.id = _require_non_empty(self.id, "track id")
        self.title = _require_non_empty(self.title, "title")
        self.artist = _require_non_empty(self.artist, "artist")
        self.genre = (self.genre or "unknown").strip().lower()
        self.tags = [str(t).strip().lower() for t in self.tags if str(t).strip()]
        if float(self.duration_sec) <= 0:
            raise ValidationError("duration_sec must be positive")
        if not 30 <= float(self.tempo_bpm) <= 300:
            raise ValidationError("tempo_bpm must be between 30 and 300")
        for name in ("energy", "danceability", "valence", "acousticness", "popularity"):
            setattr(self, name, _unit(getattr(self, name), name))
        if not 1900 <= int(self.year) <= 2100:
            raise ValidationError("year must be between 1900 and 2100")

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Track":
        allowed = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in allowed})


@dataclass
class User:
    id: str
    name: str
    favorite_genres: List[str] = field(default_factory=list)
    favorite_artists: List[str] = field(default_factory=list)
    disliked_genres: List[str] = field(default_factory=list)
    liked_track_ids: List[str] = field(default_factory=list)
    disliked_track_ids: List[str] = field(default_factory=list)
    followed_artists: List[str] = field(default_factory=list)
    target_energy: float = 0.5
    target_valence: float = 0.5

    def __post_init__(self):
        self.id = _require_non_empty(self.id, "user id")
        self.name = _require_non_empty(self.name, "name")
        self.favorite_genres = [g.strip().lower() for g in self.favorite_genres if g.strip()]
        self.disliked_genres = [g.strip().lower() for g in self.disliked_genres if g.strip()]
        self.target_energy = clamp(self.target_energy)
        self.target_valence = clamp(self.target_valence)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        allowed = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in data.items() if k in allowed})


@dataclass
class Rating:
    user_id: str
    track_id: str
    score: float  # 1..5
    timestamp: float = 0.0

    def __post_init__(self):
        _require_non_empty(self.user_id, "user_id")
        _require_non_empty(self.track_id, "track_id")
        if not 1.0 <= float(self.score) <= 5.0:
            raise ValidationError("rating score must be between 1 and 5")

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ListeningEvent:
    user_id: str
    track_id: str
    timestamp: float = 0.0
    seconds_played: float = 0.0
    completed: bool = False
    skipped: bool = False
    context: str = "library"  # library | playlist | radio | search

    def __post_init__(self):
        _require_non_empty(self.user_id, "user_id")
        _require_non_empty(self.track_id, "track_id")
        if float(self.seconds_played) < 0:
            raise ValidationError("seconds_played must be non-negative")
        if self.completed and self.skipped:
            raise ValidationError("an event cannot be both completed and skipped")

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Playlist:
    id: str
    name: str
    track_ids: List[str] = field(default_factory=list)
    description: str = ""
    owner_id: str = ""
    is_public: bool = True

    def __post_init__(self):
        self.id = _require_non_empty(self.id, "playlist id")
        self.name = _require_non_empty(self.name, "playlist name")

    def add(self, track_id: str) -> bool:
        if track_id in self.track_ids:
            return False
        self.track_ids.append(track_id)
        return True

    def remove(self, track_id: str) -> bool:
        if track_id not in self.track_ids:
            return False
        self.track_ids.remove(track_id)
        return True

    def to_dict(self) -> dict:
        return asdict(self)
