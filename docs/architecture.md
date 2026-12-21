# Architecture

## Layers

1. **Domain** — `models.py` (Track, User, Rating, ListeningEvent, Playlist)
   with validation in `__post_init__`; `errors.py` for domain exceptions.
2. **Stores** — `catalog.py` (tracks, filtering, aggregation) and
   `users.py` (registry, like/dislike/follow taste actions).
3. **Signals** — `features.py` (audio-feature vectors, cosine/euclidean,
   blended track similarity, mood labels) and `collaborative.py`
   (user-based CF over 1–5 ratings).
4. **Intelligence** — `recommender.py` (content, popularity, cold-start,
   collaborative, hybrid blending, MMR diversity, explanations) and
   `playlist.py` (mood presets, radio, energy-arc sequencing,
   duration filling).
5. **Discovery & insight** — `search.py` (token/prefix/fuzzy search,
   autocomplete), `analytics.py` (plays, skip/completion rates, top
   genres/artists, daily trends, catalog summary), `reporting.py`
   (Markdown reports).
6. **Interfaces** — `api.py` (`MusicPlatformAPI`, dict-in/dict-out facade
   ready to sit behind HTTP) and `cli.py` (`python -m music_reco ...`).
7. **Persistence** — `persistence.py` snapshots the whole platform
   (tracks, users, ratings, events) to a single JSON file and restores it.

## Design choices

- **Stdlib only**: dataclasses, collections, math, json, argparse, unittest.
- **Explanations everywhere**: every recommendation carries human-readable
  reasons merged across blended strategies.
- **Exclusions are invariant**: liked, disliked, and disliked-genre tracks
  never appear in any strategy's output.
- **Deterministic seed data** (`seed.py`) makes demos and tests reproducible.
- **Validation at the boundary**: `validation.py` checks API payloads;
  models re-validate so direct construction is equally safe.
