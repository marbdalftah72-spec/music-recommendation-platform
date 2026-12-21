# API Reference — `MusicPlatformAPI`

All methods return JSON-serialisable dicts with an `"ok": True` flag and
raise `ValidationError`, `NotFoundError`, or `DuplicateError` on bad input.

## Catalog

- `add_track(data)` — validate + insert a track dict.
- `get_track(track_id)`, `list_tracks(limit=50, genre=None)`.
- `search(query, limit=20)` — ranked fuzzy search over title/artist/album/genre/tags.
- `autocomplete(prefix, limit=10)`.

## Users & feedback

- `register_user(data)`, `get_user(user_id)`.
- `like(user_id, track_id)` / `dislike(...)` — mutually exclusive.
- `follow_artist(user_id, artist)`.
- `rate(user_id, track_id, score)` — 1–5; feeds collaborative filtering.
- `record_listen(user_id, track_id, seconds_played, completed, skipped, context, timestamp)`.

## Recommendations & playlists

- `recommend(user_id, limit=10, strategy="hybrid", diversify=False)` —
  strategies: `hybrid`, `content`, `collaborative`, `popularity`, `cold_start`.
- `similar(track_id, limit=10)` — nearest tracks by blended similarity.
- `create_mood_playlist(mood, limit=20, arc="rise")`.
- `create_user_playlist(user_id, limit=20, target_minutes=None)`.
- `radio(track_id, limit=20)` — seed track plus its nearest neighbours.

## Stats, reports, persistence

- `stats()` — catalog summary, user/rating/event counts.
- `user_stats(user_id)` — plays, listening time, skip/completion rates, tops.
- `report(kind, user_id=None)` — Markdown: `catalog`, `user`,
  `recommendations`, `playlist`.
- `export()` / `save(path)` / `load(path)` — full JSON state snapshot.

## CLI

```
python -m music_reco demo
python -m music_reco recommend --user user-1 --strategy content --diversify
python -m music_reco search "velvet rain"
python -m music_reco similar --track track-005
python -m music_reco playlist --mood chill --arc fall
python -m music_reco stats
python -m music_reco report --kind user --user user-1
```
