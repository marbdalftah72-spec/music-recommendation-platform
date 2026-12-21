import unittest

from music_reco.catalog import Catalog
from music_reco.collaborative import CollaborativeFilter
from music_reco.errors import EmptyCatalogError
from music_reco.models import Track, User
from music_reco.recommender import Recommender
from music_reco.seed import seed_catalog, seed_users


class TestRecommender(unittest.TestCase):
    def setUp(self):
        self.catalog = seed_catalog(32)
        self.users = {u.id: u for u in seed_users()}
        self.reco = Recommender(self.catalog)

    def test_popularity_sorted_and_excludes_liked(self):
        recs = self.reco.popularity(self.users["user-1"], 10)
        self.assertEqual(len(recs), 10)
        self.assertNotIn("track-001", [r.track.id for r in recs])
        scores = [r.score for r in recs]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_similar_excludes_seed(self):
        recs = self.reco.similar_to("track-001", 5)
        self.assertEqual(len(recs), 5)
        self.assertNotIn("track-001", [r.track.id for r in recs])
        self.assertTrue(all(r.reasons for r in recs))

    def test_content_based_excludes_liked_and_disliked(self):
        user = self.users["user-1"]
        user.disliked_track_ids = ["track-002"]
        recs = self.reco.content_based(user, 10)
        ids = [r.track.id for r in recs]
        self.assertNotIn("track-002", ids)
        for liked in user.liked_track_ids:
            self.assertNotIn(liked, ids)

    def test_cold_start_favors_genre(self):
        recs = self.reco.cold_start(self.users["user-3"], 10)
        self.assertEqual(len(recs), 10)
        self.assertTrue(any(r.track.genre == "rock" for r in recs[:5]))

    def test_content_falls_back_to_cold_start(self):
        user = User(id="new", name="New", favorite_genres=["jazz"])
        self.assertEqual(len(self.reco.content_based(user, 5)), 5)

    def test_hybrid_scores_bounded(self):
        recs = self.reco.hybrid(self.users["user-1"], 10)
        self.assertEqual(len(recs), 10)
        self.assertTrue(all(0 <= r.score <= 1.0001 for r in recs))

    def test_hybrid_custom_weights(self):
        recs = self.reco.hybrid(self.users["user-1"], 5,
                                weights={"popularity": 1.0})
        self.assertEqual(len(recs), 5)

    def test_diversify_limit_and_uniqueness(self):
        pool = self.reco.hybrid(self.users["user-1"], 20)
        chosen = self.reco.diversify(pool, 8)
        self.assertEqual(len(chosen), 8)
        self.assertEqual(len({r.track.id for r in chosen}), 8)

    def test_recommend_strategies(self):
        for strategy in ("hybrid", "content", "collaborative",
                         "popularity", "cold_start"):
            recs = self.reco.recommend(self.users["user-2"], 5, strategy)
            self.assertEqual(len(recs), 5, strategy)

    def test_recommend_unknown_strategy(self):
        with self.assertRaises(ValueError):
            self.reco.recommend(self.users["user-1"], 5, "magic")

    def test_recommend_diversified(self):
        recs = self.reco.recommend(self.users["user-1"], 6, diversify=True)
        self.assertEqual(len(recs), 6)

    def test_empty_catalog_raises(self):
        reco = Recommender(Catalog())
        with self.assertRaises(EmptyCatalogError):
            reco.popularity(None, 5)

    def test_disliked_genre_filtered(self):
        user = User(id="u", name="U", disliked_genres=["pop", "rock", "jazz",
                    "classical", "electronic", "hiphop", "folk"])
        recs = self.reco.cold_start(user, 10)
        self.assertTrue(all(r.track.genre == "ambient" for r in recs))

    def test_recommendation_to_dict(self):
        rec = self.reco.popularity(None, 1)[0]
        data = rec.to_dict()
        self.assertIn("track", data)
        self.assertIn("reasons", data)


class TestCollaborative(unittest.TestCase):
    def setUp(self):
        self.cf = CollaborativeFilter()
        data = [("a", "t1", 5), ("a", "t2", 1), ("a", "t3", 5),
                ("b", "t1", 5), ("b", "t2", 1), ("b", "t4", 5),
                ("c", "t1", 1), ("c", "t2", 5), ("c", "t4", 1)]
        for user, track, score in data:
            self.cf.add(user, track, score)

    def test_rating_count_and_means(self):
        self.assertEqual(self.cf.rating_count(), 9)
        self.assertAlmostEqual(self.cf.track_mean("t1"), 11 / 3)

    def test_similar_users_positive_opposite_negative(self):
        self.assertGreater(self.cf.user_similarity("a", "b"), 0.9)
        self.assertLess(self.cf.user_similarity("a", "c"), 0)

    def test_similarity_no_common(self):
        self.cf.add("z", "t99", 3)
        self.assertEqual(self.cf.user_similarity("a", "z"), 0.0)

    def test_neighbours_excludes_negative(self):
        neighbours = self.cf.neighbours("a")
        self.assertEqual([u for u, _ in neighbours], ["b"])

    def test_predict_known_and_unknown(self):
        self.assertEqual(self.cf.predict("a", "t1"), 5)
        predicted = self.cf.predict("a", "t4")
        self.assertGreater(predicted, 3.5)  # b loved t4, a ~ b
        self.assertTrue(1 <= self.cf.predict("ghost", "t1") <= 5)

    def test_recommend_excludes_rated_normalised(self):
        recs = self.cf.recommend("a", ["t1", "t4"], 5)
        self.assertEqual([tid for tid, _ in recs], ["t4"])
        self.assertTrue(0 <= recs[0][1] <= 1)

    def test_item_similarity(self):
        self.assertGreater(self.cf.item_similarity("t1", "t3"), 0)
        self.assertEqual(self.cf.item_similarity("t1", "missing"), 0.0)


if __name__ == "__main__":
    unittest.main()
