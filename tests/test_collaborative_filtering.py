"""
tests/test_collaborative_filtering.py
-------------------------------------
Tests for Item-Item Collaborative Filtering recommender.
"""

import os
import pytest
import numpy as np
from ml.data_preprocessing import DataLoader, Preprocessor
from ml.collaborative_filtering import ItemCollaborativeRecommender

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


@pytest.fixture(scope="module")
def cf_recommender():
    loader = DataLoader(DATA_DIR)
    books = loader.load_processed_books()
    ratings_df = loader.load_ratings_sample()
    b2i, i2b = Preprocessor.build_book_id_mappings(books)
    return ItemCollaborativeRecommender(books, ratings_df, b2i, i2b, k_neighbors=5)


def test_cf_recommend_returns_valid_books(cf_recommender):
    user_ratings = {13: 5.0, 124: 5.0, 48: 5.0}
    recs = cf_recommender.recommend(user_ratings=user_ratings, top_n=5)
    assert len(recs) == 5
    for item in recs:
        assert "book_id" in item
        assert "title" in item
        assert "score" in item
        assert 1.0 <= item["score"] <= 5.0
        assert np.isfinite(item["score"])
        assert item["algorithm"] == "Collaborative Filtering"
        assert "signals" in item
        assert "correlated_book" in item["signals"]


def test_cf_excludes_rated_books(cf_recommender):
    user_ratings = {10: 5.0, 32: 5.0, 6: 5.0}
    recs = cf_recommender.recommend(user_ratings=user_ratings, top_n=10)
    rec_bids = set(r["book_id"] for r in recs)
    assert 10 not in rec_bids
    assert 32 not in rec_bids
    assert 6 not in rec_bids


def test_cf_cold_start_insufficient_ratings(cf_recommender):
    # If user has only 1 rating, CF cannot compute meaningful overlap
    single_rating = {13: 5.0}
    recs = cf_recommender.recommend(user_ratings=single_rating, top_n=5)
    assert len(recs) == 0  # Recommends empty so hybrid/fallback handles it


def test_cf_predict_rating_single_item(cf_recommender):
    user_ratings = {13: 5.0, 124: 5.0}
    pred = cf_recommender.predict_rating(user_ratings=user_ratings, target_book_id=846)
    assert pred is not None
    assert "predicted_rating" in pred
    assert 1.0 <= pred["predicted_rating"] <= 5.0
