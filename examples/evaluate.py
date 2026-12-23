"""Offline leave-one-out evaluation of the recommendation strategies.

Builds deterministic synthetic users (one per genre, each liking four
same-genre tracks from a 64-track seed catalog), holds out one liked track
per user, and reports Hit@5, Hit@10 and MRR for every strategy against the
popularity baseline. Pure standard library, like the platform itself.

Run:  python3 examples/evaluate.py
"""
from __future__ import annotations

import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from music_reco import MusicPlatformAPI          # noqa: E402
from music_reco.models import User               # noqa: E402
from music_reco.seed import seed_catalog         # noqa: E402

STRATEGIES = ["content", "collaborative", "popularity", "cold_start", "hybrid"]


def build_users(catalog):
    """One synthetic user per genre, liking the first four tracks of it."""
    by_genre = defaultdict(list)
    for track in catalog.all():
        by_genre[track.genre].append(track.id)
    users = []
    for genre, track_ids in sorted(by_genre.items()):
        if len(track_ids) >= 4:
            users.append(User(id=f"eval-{genre}", name=genre.title(),
                              favorite_genres=[genre],
                              liked_track_ids=track_ids[:4]))
    return users


def evaluate(limit=10):
    catalog = seed_catalog(64)
    results = {s: {"hit5": 0, "hit10": 0, "rr": 0.0, "n": 0}
               for s in STRATEGIES}
    for user in build_users(catalog):
        for held_out in user.liked_track_ids:
            api = MusicPlatformAPI(seed_catalog(64))
            train = User(id=user.id, name=user.name,
                         favorite_genres=list(user.favorite_genres),
                         liked_track_ids=[t for t in user.liked_track_ids
                                          if t != held_out])
            api.register_user(train.to_dict())
            for strategy in STRATEGIES:
                recs = api.recommend(user.id, limit=limit,
                                     strategy=strategy)["recommendations"]
                ids = [r["track"]["id"] for r in recs]
                row = results[strategy]
                row["n"] += 1
                if held_out in ids[:5]:
                    row["hit5"] += 1
                if held_out in ids[:10]:
                    row["hit10"] += 1
                    row["rr"] += 1.0 / (ids.index(held_out) + 1)
    return results


def main():
    results = evaluate()
    print(f"{'strategy':<15}{'cases':>6}{'Hit@5':>9}{'Hit@10':>9}{'MRR':>8}")
    for strategy in STRATEGIES:
        r = results[strategy]
        print(f"{strategy:<15}{r['n']:>6}{r['hit5'] / r['n']:>9.3f}"
              f"{r['hit10'] / r['n']:>9.3f}{r['rr'] / r['n']:>8.3f}")
    print("\nLeave-one-out over synthetic genre users on the 64-track seed "
          "catalog.\nSmall deterministic fixture for regression checking, "
          "not a benchmark claim.")


if __name__ == "__main__":
    main()
