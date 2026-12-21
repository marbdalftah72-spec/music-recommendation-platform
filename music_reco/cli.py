"""Command-line interface: python -m music_reco <command> [options]."""
from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from .api import MusicPlatformAPI
from .seed import seed_catalog, seed_users


def build_demo_api() -> MusicPlatformAPI:
    api = MusicPlatformAPI(seed_catalog(32))
    for user in seed_users():
        api.register_user(user.to_dict())
    # A little rating history so collaborative filtering has signal.
    for user_id, track_id, score in [
            ("user-1", "track-001", 5), ("user-1", "track-005", 5),
            ("user-1", "track-009", 4), ("user-2", "track-003", 5),
            ("user-2", "track-007", 4), ("user-3", "track-002", 5),
            ("user-3", "track-010", 4), ("user-3", "track-001", 3)]:
        api.rate(user_id, track_id, score)
    api.record_listen("user-1", "track-001", 200, completed=True, context="playlist")
    api.record_listen("user-1", "track-005", 180, completed=True, context="radio")
    return api


def _print_recommendations(payload: dict) -> None:
    for i, rec in enumerate(payload["recommendations"], 1):
        t = rec["track"]
        print(f"{i:2d}. {t['title']} — {t['artist']} ({t['genre']}) "
              f"score={rec['score']:.3f}")
        for reason in rec["reasons"][:2]:
            print(f"     - {reason}")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="music_reco",
                                     description="Music Recommendation Platform")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("demo", help="run a seeded end-to-end demo")
    sub.add_parser("stats", help="print catalog statistics as JSON")

    p = sub.add_parser("recommend", help="recommend tracks for a demo user")
    p.add_argument("--user", default="user-1")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--strategy", default="hybrid",
                   choices=["hybrid", "content", "collaborative", "popularity", "cold_start"])
    p.add_argument("--diversify", action="store_true")

    p = sub.add_parser("search", help="search the seeded catalog")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=10)

    p = sub.add_parser("similar", help="tracks similar to a seed track")
    p.add_argument("--track", default="track-001")
    p.add_argument("--limit", type=int, default=10)

    p = sub.add_parser("playlist", help="generate a mood playlist")
    p.add_argument("--mood", default="workout",
                   choices=["workout", "focus", "chill", "party", "sleep", "happy", "melancholy"])
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--arc", default="rise",
                   choices=["rise", "fall", "peak", "valley", "flat"])

    p = sub.add_parser("report", help="print a Markdown report")
    p.add_argument("--kind", default="catalog",
                   choices=["catalog", "user", "recommendations"])
    p.add_argument("--user", default="user-1")

    args = parser.parse_args(argv)
    api = build_demo_api()

    if args.command == "demo":
        print("== Music Recommendation Platform demo ==")
        print(json.dumps(api.stats()["catalog"], indent=2))
        print("\nRecommendations for user-1 (hybrid):")
        _print_recommendations(api.recommend("user-1", 5))
        print("\nWorkout playlist:")
        playlist = api.create_mood_playlist("workout", 5)["playlist"]
        for tid in playlist["track_ids"]:
            t = api.get_track(tid)["track"]
            print(f"  - {t['title']} — {t['artist']} (energy {t['energy']:.2f})")
    elif args.command == "stats":
        print(json.dumps(api.stats(), indent=2, default=str))
    elif args.command == "recommend":
        _print_recommendations(api.recommend(args.user, args.limit,
                                             args.strategy, args.diversify))
    elif args.command == "search":
        for result in api.search(args.query, args.limit)["results"]:
            t = result["track"]
            print(f"{t['title']} — {t['artist']} ({t['genre']}) score={result['score']}")
    elif args.command == "similar":
        _print_recommendations(api.similar(args.track, args.limit))
    elif args.command == "playlist":
        payload = api.create_mood_playlist(args.mood, args.limit, args.arc)
        print(payload["playlist"]["name"],
              f"({payload['duration_sec']:.0f}s total)")
        for tid in payload["playlist"]["track_ids"]:
            t = api.get_track(tid)["track"]
            print(f"  - {t['title']} — {t['artist']} (energy {t['energy']:.2f})")
    elif args.command == "report":
        print(api.report(args.kind, args.user)["report"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
