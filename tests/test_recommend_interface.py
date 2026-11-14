"""
tests/test_recommend_interface.py
---------------------------------
Tests for the unified common recommendation interface.
"""

import os
import pytest
from ml.recommend import RecommenderSystem, get_recommendations

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


@pytest.fixture(scope="module")
def system():
    return RecommenderSystem(data_dir=DATA_DIR)


def test_unified_interface_popularity(system):
    recs = system.get_recommendations(method="popularity", top_n=5)
    assert len(recs) == 5
    for r in recs:
        assert r["algorithm"] == "Popularity-Based"
        assert "weighted_rating" in r["signals"]


def test_unified_interface_content(system):
    recs = system.get_recommendations(
        method="content",
        user_ratings={13: 5.0, 124: 5.0},
        top_n=5
    )
    assert len(recs) == 5
    assert recs[0]["algorithm"] == "Content-Based"


def test_unified_interface_collaborative(system):
    recs = system.get_recommendations(
        method="collaborative",
        user_ratings={13: 5.0, 124: 5.0},
        top_n=5
    )
    assert len(recs) == 5
    assert recs[0]["algorithm"] == "Collaborative Filtering"


def test_unified_interface_hybrid(system):
    recs = system.get_recommendations(
        method="hybrid",
        user_ratings={13: 5.0, 124: 5.0},
        alpha=0.6,
        top_n=5
    )
    assert len(recs) == 5
    assert recs[0]["algorithm"] == "Hybrid Recommender"


def test_invalid_method_raises_value_error(system):
    with pytest.raises(ValueError, match="Unknown recommendation method"):
        system.get_recommendations(method="invalid_algorithm_name", user_ratings={})


def test_public_get_recommendations_function():
    recs = get_recommendations(
        method="popularity",
        top_n=3,
        data_dir=DATA_DIR
    )
    assert len(recs) == 3
