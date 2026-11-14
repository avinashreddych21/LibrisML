"""
tests/test_dynamic_preferences.py
---------------------------------
Tests for dynamic user preference updates and real-time recommendation shifts.
"""

import os
import pytest
from ml.recommend import RecommenderSystem

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


@pytest.fixture(scope="module")
def system():
    return RecommenderSystem(data_dir=DATA_DIR)


def test_dynamic_rating_shifts_recommendations(system):
    # Base user profile: likes classic sci-fi
    initial_ratings = {13: 5.0, 124: 5.0}  # 1984, Dune
    recs_before = system.recommend_content(user_ratings=initial_ratings, top_n=10)
    titles_before = [r["title"] for r in recs_before]

    # User interacts with and rates romance / fantasy: 10 (Pride and Prejudice) with 5.0
    updated_ratings = dict(initial_ratings)
    updated_ratings[10] = 5.0
    recs_after = system.recommend_content(user_ratings=updated_ratings, top_n=10)
    titles_after = [r["title"] for r in recs_after]

    # The recommendations after rating Pride and Prejudice must change to reflect romance/classics
    assert titles_before != titles_after
    # Book 10 itself must be excluded from recommendations
    assert 10 not in [r["book_id"] for r in recs_after]


def test_dynamic_interaction_signals(system):
    # Test that adding an interaction (e.g. like or purchase) alters profile vector
    user_ratings = {13: 4.0}
    recs_no_interaction = system.recommend_content(
        user_ratings=user_ratings,
        interactions=[],
        top_n=5
    )

    # Adding a strong purchase interaction for Dune (124)
    recs_with_purchase = system.recommend_content(
        user_ratings=user_ratings,
        interactions=[(124, "purchase", 2.0)],
        top_n=5
    )

    scores_no = [r["score"] for r in recs_no_interaction]
    scores_with = [r["score"] for r in recs_with_purchase]
    assert scores_no != scores_with
