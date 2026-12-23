# Music Recommendation Platform

A runnable music recommendation platform in **pure Python 3 standard
library** — no third-party dependencies. It combines content-based filtering
over audio features, user-based collaborative filtering over ratings,
popularity and cold-start strategies, hybrid blending with explanations,
diversity (MMR) reranking, mood/radio/personalised playlist generation with
energy-arc sequencing, fuzzy catalog search, listening analytics, Markdown
reporting, JSON persistence, an API-like facade, and a CLI.

## Quick start

```bash
cd project94-music-recommendation-platform
python3 -m music_reco demo
python3 -m music_reco recommend --user user-1 --limit 10 --strategy hybrid --diversify
python3 -m music_reco search midnight
python3 -m music_reco similar --track track-001
python3 -m music_reco playlist --mood workout --arc peak
python3 -m music_reco stats
python3 -m music_reco report --kind recommendations --user user-1
```

## Library use

```python
from music_reco import MusicPlatformAPI
from music_reco.seed import seed_catalog, seed_users

api = MusicPlatformAPI(seed_catalog(32))
for user in seed_users():
    api.register_user(user.to_dict())

api.rate("user-1", "track-010", 5)
api.record_listen("user-1", "track-001", 200, completed=True)

for rec in api.recommend("user-1", limit=5, strategy="hybrid")["recommendations"]:
    print(rec["track"]["title"], rec["score"], rec["reasons"])

playlist = api.create_mood_playlist("focus", limit=12, arc="rise")
print(api.stats())
api.save("state.json")          # full JSON snapshot
api2 = MusicPlatformAPI(); api2.load("state.json")
```

Every `MusicPlatformAPI` method takes plain values/dicts and returns
JSON-serialisable dicts, so it can sit directly behind an HTTP layer.

## Recommendation strategies

| Strategy | Signal |
|---|---|
| `content` | Cosine similarity between a track's audio-feature vector (energy, danceability, valence, acousticness, tempo, popularity) and the centroid of the user's liked tracks, plus genre/artist affinity |
| `collaborative` | User-based CF: Pearson-style similarity over co-rated tracks, mean-centred rating prediction |
| `popularity` | Catalog popularity, excluding liked/disliked tracks |
| `cold_start` | Favorite genres + energy/valence mood targets + popularity (new users) |
| `hybrid` | Weighted, score-normalised blend of content + collaborative + popularity, with human-readable reasons |
| diversity | Optional MMR reranking (`--diversify`) to avoid near-duplicate picks |

Liked/disliked tracks and disliked genres are always excluded.

## Playlists

Mood presets (`workout`, `focus`, `chill`, `party`, `sleep`, `happy`,
`melancholy`), seed-track radio, and personalised playlists — each sequenced
along an energy arc (`rise`, `fall`, `peak`, `valley`, `flat`) and optionally
filled to a target duration.

## Project layout

```
music_reco/
  models.py         Track, User, Rating, ListeningEvent, Playlist
  errors.py         domain exceptions
  validation.py     dict-payload validation for the API layer
  features.py       audio-feature vectors, similarity, mood labels
  catalog.py        track store, filtering, aggregation
  users.py          user registry and taste actions
  collaborative.py  user-based collaborative filtering
  recommender.py    content / popularity / cold-start / hybrid / MMR
  playlist.py       mood presets, radio, energy sequencing
  search.py         token/prefix/fuzzy search + autocomplete
  analytics.py      listening stats, trends, catalog summary
  persistence.py    JSON export/import of full platform state
  reporting.py      Markdown reports
  seed.py           deterministic fictional demo catalog
  api.py            MusicPlatformAPI facade (dict in / dict out)
  cli.py            command-line interface
tests/              unittest suite (50+ tests)
docs/               architecture, API reference, algorithms
examples/           runnable example script
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).


---

## 🖼️ Project Snapshot

![Music Recommendation Platform cover](https://capsule-render.vercel.app/api?type=waving&color=0:0f2027,50:203a43,100:2c5364&height=160&section=header&text=Music%20Recommendation&fontSize=38&fontColor=ffffff&animation=fadeIn)

![Music Recommendation Platform repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=music-recommendation-platform&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [💼 LinkedIn](https://www.linkedin.com/in/ammar-abdelfttah-4279b0325/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)

---

## Project identity and evaluation

<p align="center">
  <img src="assets/logo.svg" alt="Music Recommendation Platform logo" width="160" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.9+" />
  <img src="https://img.shields.io/badge/Tests-86_passing-2ea44f?style=for-the-badge&logo=githubactions&logoColor=white" alt="86 tests passing" />
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge&logo=creative-commons&logoColor=white" alt="MIT license" />
</p>

The logo shows a musical note wired to recommendation nodes: content-based
filtering over audio features, collaborative filtering over ratings, and the
hybrid blend that ranks the final list with explanations.

### Measured strategy evaluation

`python3 examples/evaluate.py` runs a deterministic leave-one-out check
(32 hold-out cases over synthetic genre users on a 64-track seed catalog).
Full method and reading notes: [docs/EVALUATION.md](docs/EVALUATION.md).

| Strategy | Hit@5 | Hit@10 | MRR |
|---|---:|---:|---:|
| content | 1.000 | 1.000 | 0.268 |
| collaborative | 0.156 | 0.344 | 0.095 |
| popularity | 0.094 | 0.188 | 0.061 |
| cold_start | 1.000 | 1.000 | 0.420 |
| hybrid | 0.781 | 1.000 | 0.336 |

### More

- [Evaluation method](docs/EVALUATION.md) · [Contributing](CONTRIBUTING.md) · [Security policy](SECURITY.md)
- [Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [LinkedIn](https://www.linkedin.com/in/ammar-abdelfattah-ai/) · [GitHub profile](https://github.com/marbdalftah72-spec)
