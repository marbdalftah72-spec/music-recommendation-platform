import unittest

from music_reco.catalog import Catalog
from music_reco.errors import DuplicateError, NotFoundError, ValidationError
from music_reco.features import (centroid, cosine_similarity,
                                 euclidean_distance, feature_vector,
                                 mood_label, track_similarity)
from music_reco.models import ListeningEvent, Playlist, Rating, Track, User
from music_reco.seed import seed_catalog, seed_tracks, seed_users
from music_reco.users import UserRegistry
from music_reco.utils import (chunk, clamp, dedupe_preserve_order,
                              format_duration, normalize_scores, slugify,
                              weighted_average)
from music_reco.validation import (sanitize_text, validate_limit,
                                   validate_rating, validate_track_dict)


def make_track(tid="t1", **kw):
    base = dict(title="Song", artist="Artist", genre="pop")
    base.update(kw)
    return Track(id=tid, **base)


class TestModels(unittest.TestCase):
    def test_track_defaults(self):
        t = make_track()
        self.assertEqual(t.genre, "pop")
        self.assertEqual(t.duration_sec, 180.0)

    def test_track_genre_lowercased_and_tags_cleaned(self):
        t = make_track(genre="POP", tags=[" Chill ", ""])
        self.assertEqual(t.genre, "pop")
        self.assertEqual(t.tags, ["chill"])

    def test_track_empty_title_rejected(self):
        with self.assertRaises(ValidationError):
            make_track(title="  ")

    def test_track_energy_out_of_range(self):
        with self.assertRaises(ValidationError):
            make_track(energy=1.5)

    def test_track_bad_duration(self):
        with self.assertRaises(ValidationError):
            make_track(duration_sec=0)

    def test_track_bad_tempo(self):
        with self.assertRaises(ValidationError):
            make_track(tempo_bpm=500)

    def test_track_bad_year(self):
        with self.assertRaises(ValidationError):
            make_track(year=1800)

    def test_track_round_trip(self):
        t = make_track(tags=["a"])
        self.assertEqual(Track.from_dict(t.to_dict()).to_dict(), t.to_dict())

    def test_user_clamps_targets(self):
        u = User(id="u1", name="A", target_energy=2.0, target_valence=-1)
        self.assertEqual(u.target_energy, 1.0)
        self.assertEqual(u.target_valence, 0.0)

    def test_rating_range(self):
        Rating("u", "t", 5)
        with self.assertRaises(ValidationError):
            Rating("u", "t", 6)

    def test_event_completed_and_skipped_conflict(self):
        with self.assertRaises(ValidationError):
            ListeningEvent("u", "t", completed=True, skipped=True)

    def test_playlist_add_remove_dedupe(self):
        p = Playlist(id="p1", name="Mix")
        self.assertTrue(p.add("t1"))
        self.assertFalse(p.add("t1"))
        self.assertTrue(p.remove("t1"))
        self.assertFalse(p.remove("t1"))


class TestCatalog(unittest.TestCase):
    def setUp(self):
        self.catalog = seed_catalog(32)

    def test_len_and_contains(self):
        self.assertEqual(len(self.catalog), 32)
        self.assertIn("track-001", self.catalog)

    def test_duplicate_rejected_and_replace(self):
        with self.assertRaises(DuplicateError):
            self.catalog.add(seed_tracks(1)[0])
        self.catalog.add(seed_tracks(1)[0], replace=True)
        self.assertEqual(len(self.catalog), 32)

    def test_get_missing(self):
        with self.assertRaises(NotFoundError):
            self.catalog.get("nope")

    def test_remove(self):
        self.catalog.remove("track-001")
        self.assertEqual(len(self.catalog), 31)

    def test_by_genre_artist_tag(self):
        self.assertTrue(all(t.genre == "pop" for t in self.catalog.by_genre("POP")))
        self.assertTrue(self.catalog.by_artist("Nova Lane"))
        self.assertTrue(self.catalog.by_tag("seed"))

    def test_filter(self):
        result = self.catalog.filter(genre="jazz", min_energy=0.1)
        self.assertTrue(all(t.genre == "jazz" for t in result))
        self.assertTrue(all(t.energy >= 0.1 for t in result))

    def test_top_popular_sorted(self):
        top = self.catalog.top_popular(5)
        pops = [t.popularity for t in top]
        self.assertEqual(pops, sorted(pops, reverse=True))

    def test_genres_counter_sums(self):
        self.assertEqual(sum(self.catalog.genres().values()), 32)


class TestUsers(unittest.TestCase):
    def setUp(self):
        self.registry = UserRegistry()
        self.registry.register(User(id="u1", name="Alex"))

    def test_duplicate_user(self):
        with self.assertRaises(DuplicateError):
            self.registry.register(User(id="u1", name="Other"))

    def test_like_clears_dislike(self):
        self.registry.dislike("u1", "t1")
        user = self.registry.like("u1", "t1")
        self.assertIn("t1", user.liked_track_ids)
        self.assertNotIn("t1", user.disliked_track_ids)

    def test_follow_unfollow(self):
        self.registry.follow_artist("u1", "Nova Lane")
        self.registry.follow_artist("u1", "Nova Lane")
        self.assertEqual(len(self.registry.get("u1").followed_artists), 1)
        self.registry.unfollow_artist("u1", "Nova Lane")
        self.assertEqual(self.registry.get("u1").followed_artists, [])

    def test_missing_user(self):
        with self.assertRaises(NotFoundError):
            self.registry.get("ghost")
        self.assertIsNone(self.registry.find("ghost"))


class TestFeaturesUtilsValidation(unittest.TestCase):
    def test_feature_vector_length_and_range(self):
        v = feature_vector(make_track())
        self.assertEqual(len(v), 6)
        self.assertTrue(all(0 <= x <= 1 for x in v))

    def test_cosine_identical_and_orthogonal(self):
        self.assertAlmostEqual(cosine_similarity([1, 0], [1, 0]), 1.0)
        self.assertAlmostEqual(cosine_similarity([1, 0], [0, 1]), 0.0)
        self.assertEqual(cosine_similarity([0, 0], [1, 1]), 0.0)

    def test_euclidean(self):
        self.assertAlmostEqual(euclidean_distance([0, 0], [3, 4]), 5.0)

    def test_track_similarity_self_high(self):
        t = make_track(tags=["x"])
        self.assertGreater(track_similarity(t, t), 0.9)

    def test_centroid_empty_and_nonempty(self):
        self.assertEqual(centroid([]), [0.0] * 6)
        self.assertEqual(len(centroid([make_track()])), 6)

    def test_mood_labels(self):
        self.assertEqual(mood_label(make_track(energy=0.9, valence=0.9)), "euphoric")
        self.assertEqual(mood_label(make_track(energy=0.2, valence=0.2)), "melancholic")

    def test_utils(self):
        self.assertEqual(clamp(5), 1.0)
        self.assertEqual(slugify("Hello World!"), "hello-world")
        self.assertEqual(format_duration(185), "3:05")
        self.assertEqual(format_duration(3725), "1:02:05")
        self.assertEqual(chunk([1, 2, 3], 2), [[1, 2], [3]])
        self.assertEqual(dedupe_preserve_order([1, 1, 2]), [1, 2])
        self.assertAlmostEqual(weighted_average([(10, 1), (20, 3)]), 17.5)
        self.assertEqual(normalize_scores({"a": 5, "b": 5}), {"a": 1.0, "b": 1.0})

    def test_validation_helpers(self):
        with self.assertRaises(ValidationError):
            validate_track_dict({"id": "x"})
        with self.assertRaises(ValidationError):
            validate_rating(9)
        self.assertEqual(validate_limit(10000), 100)
        self.assertEqual(sanitize_text("  a   b "), "a b")

    def test_seed_deterministic(self):
        self.assertEqual([t.id for t in seed_tracks(5)],
                         [t.id for t in seed_tracks(5)])
        self.assertEqual(len(seed_users()), 3)


if __name__ == "__main__":
    unittest.main()
