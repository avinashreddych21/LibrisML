"""
tests/test_content_based.py
---------------------------
Tests for Content-Based Filtering recommender.
"""

import os
import pytest
import numpy as np
from ml.data_preprocessing import DataLoader, Preprocessor
from ml.content_based import ContentBasedRecommender

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


@pytest.fixture(scope="module")
def content_recommender():
    loader = DataLoader(DATA_DIR)
    books = loader.load_processed_books()
    tfidf = loader.load_tfidf_matrix()
    b2i, i2b = Preprocessor.build_book_id_mappings(books)
    top_sim = loader.load_top_similar_books()
    return ContentBasedRecommender(books, tfidf, b2i, i2b, top_sim)


def test_content_recommend_returns_valid_books(content_recommender):
    # Aarav ratings: 13 (1984), 124 (Dune)
    recs = content_recommender.recommend(
        ratings={13: 5.0, 124: 5.0},
        top_n=5
    )
    assert len(recs) == 5
    for item in recs:
        assert "book_id" in item
        assert "title" in item
        assert "score" in item
        assert 0.0 <= item["score"] <= 1.0
        assert np.isfinite(item["score"])
        assert item["algorithm"] == "Content-Based"
        assert item["score_type"] == "TF-IDF Cosine Similarity"
        assert "explanation" in item


def test_previously_rated_books_excluded(content_recommender):
    rated = {13: 5.0, 124: 5.0, 48: 5.0}
    recs = content_recommender.recommend(
        ratings=rated,
        exclude_book_ids={188},  # e.g. saved in library
        top_n=10
    )
    rec_bids = set(r["book_id"] for r in recs)
    # None of the rated or excluded books should appear in recommendations
    assert 13 not in rec_bids
    assert 124 not in rec_bids
    assert 48 not in rec_bids
    assert 188 not in rec_bids


def test_cold_start_user_fallback(content_recommender):
    # Completely new user with no ratings and no preferences
    recs = content_recommender.recommend(
        ratings={},
        fav_genres=[],
        fav_authors=[],
        top_n=5
    )
    assert len(recs) == 5
    for item in recs:
        assert item["algorithm"] == "Popularity-Based"
        assert "Cold-Start" in item["explanation"]


def test_cold_start_with_preferences(content_recommender):
    # New user with favorite genre "Science Fiction"
    recs = content_recommender.recommend(
        ratings={},
        fav_genres=["Science Fiction"],
        top_n=5
    )
    assert len(recs) == 5
    sci_fi_count = sum(1 for r in recs if "Science Fiction" in r["genres"])
    assert sci_fi_count >= 2
