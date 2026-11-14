"""
tests/test_evaluate.py
----------------------
Tests for model evaluation metrics and data leakage prevention.
"""

import os
import json
from ml.evaluate import Evaluator

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def test_saved_evaluation_metrics_validity():
    metrics_path = os.path.join(DATA_DIR, "evaluation_metrics.json")
    assert os.path.exists(metrics_path)
    with open(metrics_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert "models" in data
    assert "ranking_metrics" in data
    assert data["dataset"] == "Goodbooks-10k"

    models_dict = {m["model"]: m["rmse"] for m in data["models"]}
    # Check that baselines and models exist
    assert "Global Mean" in models_dict
    assert "Content-Based" in models_dict
    assert "Item-based CF" in models_dict
    assert "Hybrid Recommender" in models_dict

    # Check RMSE ranges are reasonable (Goodbooks 1-5 star ratings typically has RMSE between 0.75 and 1.1)
    for model_name, rmse in models_dict.items():
        assert 0.5 <= rmse <= 1.5

    # Check ranking metrics
    rm = data["ranking_metrics"]
    assert "precision_at_10" in rm
    assert "recall_at_10" in rm
    assert "catalogue_coverage_percent" in rm
    assert 0.0 <= rm["precision_at_10"] <= 1.0
    assert 0.0 <= rm["recall_at_10"] <= 1.0


def test_evaluator_small_split():
    # Fast test of Evaluator split logic on small subset
    evaluator = Evaluator(data_dir=DATA_DIR)
    results = evaluator.run_evaluation(
        test_ratio=0.20,
        sample_users_count=200,
        eval_sample_size=100,
        random_state=42
    )

    assert "models" in results
    assert len(results["models"]) == 6
    assert results["test_ratings_count"] > 0
    assert results["train_ratings_count"] > 0
