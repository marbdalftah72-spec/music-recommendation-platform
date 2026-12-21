"""Runnable example: python3 examples/demo.py (from the project root)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from music_reco import MusicPlatformAPI
from music_reco.seed import seed_catalog, seed_users


def main():
    api = MusicPlatformAPI(seed_catalog(32))
    for user in seed_users():
        api.register_user(user.to_dict())
    api.rate("user-1", "track-010", 5)
    api.record_listen("user-1", "track-001", 200, completed=True)

    print("Hybrid recommendations for user-1:")
    for rec in api.recommend("user-1", 5, diversify=True)["recommendations"]:
        print(f"  {rec['track']['title']} — {rec['track']['artist']} "
              f"({rec['score']:.3f}) {rec['reasons'][0]}")

    print("\nSearch 'velvet':")
    for hit in api.search("velvet")["results"]:
        print(f"  {hit['track']['title']} — {hit['track']['artist']}")

    playlist = api.create_user_playlist("user-2", target_minutes=15)["playlist"]
    print(f"\n{playlist['name']}: {len(playlist['track_ids'])} tracks")
    print("\nCatalog stats:", api.stats()["catalog"]["genres"])


if __name__ == "__main__":
    main()
