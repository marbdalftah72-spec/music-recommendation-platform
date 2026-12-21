import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from music_reco.api import MusicPlatformAPI
from music_reco.cli import build_demo_api, main
from music_reco.errors import DuplicateError, NotFoundError, ValidationError
from music_reco.persistence import (catalog_from_data, catalog_to_data,
                                    load_json, save_json)
from music_reco.reporting import (catalog_report, playlist_report,
                                  recommendation_report, user_report)
from music_reco.seed import seed_catalog, seed_users


class TestAPI(unittest.TestCase):
    def setUp(self):
        self.api = MusicPlatformAPI(seed_catalog(32))
        for user in seed_users():
            self.api.register_user(user.to_dict())

    def test_add_and_get_track(self):
        result = self.api.add_track({"id": "new-1", "title": "New Song",
                                     "artist": "Someone", "genre": "pop"})
        self.assertTrue(result["ok"])
        self.assertEqual(self.api.get_track("new-1")["track"]["title"], "New Song")
        with self.assertRaises(DuplicateError):
            self.api.add_track({"id": "new-1", "title": "X", "artist": "Y"})
        with self.assertRaises(ValidationError):
            self.api.add_track({"id": "bad"})

    def test_list_and_search(self):
        self.assertEqual(self.api.list_tracks(5)["count"], 5)
        self.assertTrue(all(t["genre"] == "jazz"
                            for t in self.api.list_tracks(50, "jazz")["tracks"]))
        self.assertTrue(self.api.search("midnight")["results"])
        self.assertIn("Nova Lane", self.api.autocomplete("nov")["suggestions"])

    def test_like_dislike_follow(self):
        self.api.like("user-3", "track-002")
        self.assertIn("track-002",
                      self.api.get_user("user-3")["user"]["liked_track_ids"])
        self.api.dislike("user-3", "track-002")
        self.assertNotIn("track-002",
                         self.api.get_user("user-3")["user"]["liked_track_ids"])
        self.api.follow_artist("user-3", "Nova Lane")
        with self.assertRaises(NotFoundError):
            self.api.like("user-3", "missing-track")

    def test_rate_and_listen(self):
        result = self.api.rate("user-1", "track-010", 4)
        self.assertEqual(result["rating"]["score"], 4)
        with self.assertRaises(ValidationError):
            self.api.rate("user-1", "track-010", 9)
        self.api.record_listen("user-1", "track-010", 200, completed=True)
        stats = self.api.user_stats("user-1")["summary"]
        self.assertEqual(stats["plays"], 1)

    def test_recommend_and_similar(self):
        recs = self.api.recommend("user-1", 5)["recommendations"]
        self.assertEqual(len(recs), 5)
        self.assertTrue(recs[0]["reasons"])
        similar = self.api.similar("track-001", 5)["recommendations"]
        self.assertEqual(len(similar), 5)

    def test_playlists_via_api(self):
        mood = self.api.create_mood_playlist("party", 8)
        self.assertGreater(mood["duration_sec"], 0)
        personal = self.api.create_user_playlist("user-1", 10)
        self.assertEqual(personal["playlist"]["owner_id"], "user-1")
        radio = self.api.radio("track-001", 6)
        self.assertEqual(radio["playlist"]["track_ids"][0], "track-001")

    def test_stats_and_reports(self):
        stats = self.api.stats()
        self.assertEqual(stats["catalog"]["track_count"], 32)
        self.assertEqual(stats["users"], 3)
        self.assertIn("Catalog Report", self.api.report("catalog")["report"])
        self.assertIn("Recommendations",
                      self.api.report("recommendations", "user-1")["report"])
        with self.assertRaises(ValueError):
            self.api.report("nope")

    def test_export_shape(self):
        state = self.api.export()["state"]
        self.assertEqual(state["version"], 1)
        self.assertEqual(len(state["tracks"]), 32)
        self.assertEqual(len(state["users"]), 3)


class TestPersistenceReporting(unittest.TestCase):
    def test_save_load_round_trip(self):
        api = build_demo_api()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "nested", "state.json")
            api.save(path)
            restored = MusicPlatformAPI()
            result = restored.load(path)
            self.assertEqual(result["tracks"], 32)
            self.assertEqual(result["users"], 3)
            self.assertEqual(restored.stats()["ratings"], api.stats()["ratings"])
            self.assertEqual(len(restored.recommend("user-1", 5)["recommendations"]), 5)

    def test_catalog_data_round_trip(self):
        catalog = seed_catalog(10)
        restored = catalog_from_data(catalog_to_data(catalog))
        self.assertEqual(len(restored), 10)
        self.assertEqual(restored.get("track-001").title,
                         catalog.get("track-001").title)

    def test_json_helpers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "x.json")
            save_json({"a": 1}, path)
            self.assertEqual(load_json(path), {"a": 1})

    def test_reports_content(self):
        api = build_demo_api()
        self.assertIn("Most Popular", catalog_report(api.catalog))
        user = api.users.get("user-1")
        recs = api.recommender.recommend(user, 3)
        self.assertIn(user.name, recommendation_report(user, recs))
        self.assertIn("Listening Report", user_report(api.analytics, user))
        playlist = api.playlists.from_mood("chill", 5)
        self.assertIn("Total duration", playlist_report(api.catalog, playlist))


class TestCLI(unittest.TestCase):
    def run_cli(self, argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(argv)
        return code, buffer.getvalue()

    def test_demo(self):
        code, out = self.run_cli(["demo"])
        self.assertEqual(code, 0)
        self.assertIn("Recommendations for user-1", out)

    def test_stats_command(self):
        code, out = self.run_cli(["stats"])
        self.assertEqual(code, 0)
        self.assertIn("track_count", out)

    def test_recommend_search_similar_playlist_report(self):
        for argv in (["recommend", "--user", "user-2", "--limit", "3"],
                     ["recommend", "--diversify"],
                     ["search", "midnight"],
                     ["similar", "--track", "track-002"],
                     ["playlist", "--mood", "focus"],
                     ["report", "--kind", "catalog"]):
            code, out = self.run_cli(argv)
            self.assertEqual(code, 0, argv)
            self.assertTrue(out.strip(), argv)


if __name__ == "__main__":
    unittest.main()
