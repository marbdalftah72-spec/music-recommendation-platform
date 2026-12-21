"""Deterministic fictional seed catalog for demos and tests."""
from __future__ import annotations

import random
from typing import List

from .catalog import Catalog
from .models import Track, User

_GENRES = {
    "pop": (0.72, 0.78, 0.72, 0.25, 118),
    "rock": (0.82, 0.55, 0.55, 0.20, 130),
    "jazz": (0.45, 0.45, 0.60, 0.80, 95),
    "classical": (0.35, 0.30, 0.55, 0.95, 80),
    "electronic": (0.88, 0.85, 0.65, 0.10, 128),
    "hiphop": (0.75, 0.82, 0.60, 0.15, 92),
    "folk": (0.42, 0.45, 0.62, 0.88, 100),
    "ambient": (0.25, 0.30, 0.58, 0.70, 70),
}
_ARTISTS = ["Nova Lane", "The Paper Suns", "Mira Sol", "Copperfield Club",
            "Juno Waves", "Atlas Minor", "Velvet Circuit", "Harbor Lights",
            "Echo Garden", "Sable & Pine", "Neon Meadow", "Quiet Rivers"]
_TITLES = ["Midnight Signal", "Golden Hour", "Paper Hearts", "Electric Bloom",
           "Slow Parade", "Northern Sky", "Heartbeat City", "Willow Song",
           "Glass Ocean", "Firefly Season", "Second Summer", "Velvet Rain",
           "Open Road", "Starlit Avenue", "Cedar Smoke", "Ultraviolet",
           "Morning Coffee", "Wildflower", "Deep Blue", "Saturday Light",
           "Falling Leaves", "Bright Machines", "Honey Moon", "Distant Drums",
           "Amber Waves", "Silent Cinema", "Pocket Sunshine", "Riverstone",
           "Cosmic Dancer", "Last Train Home", "Ivory Coast", "Dream Logic"]


def seed_tracks(count: int = 32, seed: int = 42) -> List[Track]:
    rng = random.Random(seed)
    genres = list(_GENRES)
    tracks = []
    for i in range(count):
        genre = genres[i % len(genres)]
        energy, dance, valence, acoustic, tempo = _GENRES[genre]
        jitter = lambda v: max(0.02, min(0.98, v + rng.uniform(-0.12, 0.12)))  # noqa: E731
        tracks.append(Track(
            id=f"track-{i + 1:03d}",
            title=_TITLES[i % len(_TITLES)] + (f" {i // len(_TITLES) + 1}" if i >= len(_TITLES) else ""),
            artist=_ARTISTS[i % len(_ARTISTS)],
            album=f"Album {i // 4 + 1}",
            genre=genre,
            tags=[genre, "seed", "upbeat" if valence > 0.6 else "mellow"],
            duration_sec=rng.randint(150, 320),
            tempo_bpm=max(50, tempo + rng.randint(-12, 12)),
            energy=jitter(energy), danceability=jitter(dance),
            valence=jitter(valence), acousticness=jitter(acoustic),
            popularity=jitter(0.35 + (i % 10) / 18.0),
            year=2015 + (i % 10),
        ))
    return tracks


def seed_catalog(count: int = 32) -> Catalog:
    return Catalog(seed_tracks(count))


def seed_users() -> List[User]:
    return [
        User(id="user-1", name="Alex", favorite_genres=["pop", "electronic"],
             liked_track_ids=["track-001", "track-005", "track-009"],
             target_energy=0.8, target_valence=0.75),
        User(id="user-2", name="Sam", favorite_genres=["jazz", "folk"],
             liked_track_ids=["track-003", "track-007", "track-011"],
             target_energy=0.4, target_valence=0.6),
        User(id="user-3", name="Riley", favorite_genres=["rock"],
             target_energy=0.85, target_valence=0.55),
    ]
