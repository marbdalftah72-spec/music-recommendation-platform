import unittest

from music_reco.analytics import Analytics
from music_reco.models import ListeningEvent
from music_reco.playlist import (PlaylistBuilder, fill_duration, mood_tracks,
                                 sequence_energy)
from music_reco.search import autocomplete, levenshtein, search_tracks, tokenize
from music_reco.seed import seed_catalog, seed_users


class TestPlaylist(unittest.TestCase):
    def setUp(self):
        self.catalog = seed_catalog(32)
        self.builder = PlaylistBuilder(self.catalog)

    def test_mood_tracks_match_preset(self):
        tracks = mood_tracks(self.catalog, "workout", 20)
        self.assertTrue(tracks)
        self.assertTrue(all(t.energy >= 0.7 for t in tracks))

    def test_unknown_mood(self):
        with self.assertRaises(ValueError):
            mood_tracks(self.catalog, "angry")

    def test_sequence_arcs(self):
        tracks = self.catalog.all()[:10]
        rise = sequence_energy(tracks, "rise")
        self.assertEqual([t.energy for t in rise],
                         sorted(t.energy for t in tracks))
        fall = sequence_energy(tracks, "fall")
        self.assertEqual(fall, list(reversed(rise)))
        self.assertEqual(len(sequence_energy(tracks, "peak")), 10)
        self.assertEqual(len(sequence_energy(tracks, "valley")), 10)
        self.assertEqual(sequence_energy(tracks, "flat"), tracks)
        with self.assertRaises(ValueError):
            sequence_energy(tracks, "spiral")

    def test_fill_duration(self):
        tracks = self.catalog.all()
        chosen = fill_duration(tracks, 600)
        self.assertGreaterEqual(sum(t.duration_sec for t in chosen), 600)
        self.assertLess(sum(t.duration_sec for t in chosen[:-1]), 600)

    def test_from_mood_playlist(self):
        playlist = self.builder.from_mood("chill", 8)
        self.assertEqual(playlist.id, "mood-chill")
        self.assertLessEqual(len(playlist.track_ids), 8)
        self.assertGreater(self.builder.playlist_duration_sec(playlist), 0)

    def test_for_user_playlist(self):
        user = seed_users()[0]
        playlist = self.builder.for_user(user, 10)
        self.assertEqual(playlist.owner_id, user.id)
        self.assertLessEqual(len(playlist.track_ids), 10)
        timed = self.builder.for_user(user, 20, target_minutes=10)
        self.assertGreater(self.builder.playlist_duration_sec(timed), 0)

    def test_radio_starts_with_seed(self):
        playlist = self.builder.radio("track-001", 6)
        self.assertEqual(playlist.track_ids[0], "track-001")
        self.assertEqual(len(playlist.track_ids), 6)


class TestSearch(unittest.TestCase):
    def setUp(self):
        self.catalog = seed_catalog(32)

    def test_tokenize_and_levenshtein(self):
        self.assertEqual(tokenize("Hello, World 2!"), ["hello", "world", "2"])
        self.assertEqual(levenshtein("cat", "cat"), 0)
        self.assertEqual(levenshtein("cat", "cut"), 1)
        self.assertEqual(levenshtein("", "abc"), 3)

    def test_search_title_artist_genre(self):
        self.assertTrue(search_tracks(self.catalog, "midnight"))
        self.assertTrue(search_tracks(self.catalog, "Nova"))
        jazz = search_tracks(self.catalog, "jazz")
        self.assertTrue(jazz)

    def test_search_empty_and_no_match(self):
        self.assertEqual(search_tracks(self.catalog, ""), [])
        self.assertEqual(search_tracks(self.catalog, "zzzzqqqq"), [])

    def test_search_fuzzy_typo(self):
        # "midnght" is one edit from "midnight"
        self.assertTrue(search_tracks(self.catalog, "midnght"))

    def test_search_limit(self):
        self.assertLessEqual(len(search_tracks(self.catalog, "seed", 3)), 3)

    def test_autocomplete(self):
        suggestions = autocomplete(self.catalog, "nov")
        self.assertIn("Nova Lane", suggestions)
        self.assertEqual(autocomplete(self.catalog, ""), [])


class TestAnalytics(unittest.TestCase):
    def setUp(self):
        self.catalog = seed_catalog(32)
        self.analytics = Analytics(self.catalog)
        events = [
            ListeningEvent("user-1", "track-001", 0, 200, completed=True),
            ListeningEvent("user-1", "track-005", 86400, 180, completed=True,
                           context="radio"),
            ListeningEvent("user-1", "track-002", 90000, 10, skipped=True),
            ListeningEvent("user-2", "track-003", 0, 150, completed=True),
        ]
        for event in events:
            self.analytics.record(event)

    def test_totals_and_rates(self):
        self.assertEqual(self.analytics.total_listening_sec("user-1"), 390)
        self.assertAlmostEqual(self.analytics.skip_rate("user-1"), 1 / 3)
        self.assertAlmostEqual(self.analytics.completion_rate("user-1"), 2 / 3)
        self.assertEqual(self.analytics.skip_rate("ghost"), 0.0)

    def test_top_lists_exclude_skips(self):
        top = dict(self.analytics.top_tracks("user-1"))
        self.assertNotIn("track-002", top)
        self.assertTrue(self.analytics.top_genres("user-1"))
        self.assertTrue(self.analytics.top_artists("user-1"))

    def test_contexts_and_trend(self):
        self.assertEqual(self.analytics.listening_by_context("user-1")["radio"], 1)
        trend = self.analytics.daily_trend("user-1")
        self.assertEqual(trend[0], 1)
        self.assertEqual(trend[1], 2)

    def test_summaries(self):
        summary = self.analytics.user_summary("user-1")
        self.assertEqual(summary["plays"], 3)
        catalog = self.analytics.catalog_summary()
        self.assertEqual(catalog["track_count"], 32)
        self.assertEqual(catalog["year_range"][0], 2015)


if __name__ == "__main__":
    unittest.main()
