"""
tests/test_hybrid_recommender.py
--------------------------------
Tests for Hybrid Recommender with tunable alpha.
"""

import os
import pytest
import numpy as np
from ml.data_preprocessing import DataLoader, Preprocessor
from ml.content_based import ContentBasedRecommender
from ml.collaborative_filtering import ItemCollaborativeRecommender
from ml.hybrid_recommender import HybridRecommender

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


@pytest.fixture(scope="module")
def hybrid_recommender():
    loader = DataLoader(DATA_DIR)
    books = loader.load_processed_books()
    tfidf = loader.load_tfidf_matrix()
    ratings_df = loader.load_ratings_sample()
    b2i, i2b = Preprocessor.build_book_id_mappings(books)
    top_sim = loader.load_top_similar_books()

    cb = ContentBasedRecommender(books, tfidf, b2i, i2b, top_sim)
    cf = ItemCollaborativeRecommender(books, ratings_df, b2i, i2b)
    return HybridRecommender(books, cb, cf, default_alpha=0.5)


def test_hybrid_recommender_scoring(hybrid_recommender):
    user_ratings = {13: 5.0, 124: 5.0, 48: 5.0}
    recs = hybrid_recommender.recommend(user_ratings=user_ratings, alpha=0.5, top_n=5)
    assert len(recs) == 5
    for item in recs:
        assert item["algorithm"] == "Hybrid Recommender"
        assert 0.0 <= item["score"] <= 1.0
        assert np.isfinite(item["score"])
        assert "content_score_norm" in item["signals"]
        assert "collaborative_score_norm" in item["signals"]
        assert item["signals"]["alpha_weight"] == 0.5


def test_hybrid_tuning_alpha(hybrid_recommender):
    user_ratings = {13: 5.0, 124: 5.0}
    recs_cb_heavy = hybrid_recommender.recommend(user_ratings=user_ratings, alpha=0.9, top_n=5)
    recs_cf_heavy = hybrid_recommender.recommend(user_ratings=user_ratings, alpha=0.1, top_n=5)

    assert len(recs_cb_heavy) == 5
    assert len(recs_cf_heavy) == 5
    # The rankings or scores should reflect the changing alpha weight
    assert recs_cb_heavy[0]["signals"]["alpha_weight"] == 0.9
    assert recs_cf_heavy[0]["signals"]["alpha_weight"] == 0.1


def test_hybrid_cold_start_fallback(hybrid_recommender):
    # Completely new user with no ratings and no preferences
    recs = hybrid_recommender.recommend(user_ratings={}, top_n=5)
    assert len(recs) == 5
    for item in recs:
        assert item["algorithm"] == "Popularity-Based"
