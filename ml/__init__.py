"""
Machine Learning Book Recommendation System Package (ml)
========================================================

Core recommendation algorithms implemented in Python:
- Data Preprocessing and Feature Engineering (data_preprocessing.py)
- Content-Based Filtering with TF-IDF and Cosine Similarity (content_based.py)
- Item-Based Collaborative Filtering with Mean-Centering (collaborative_filtering.py)
- Tunable Hybrid Recommendation Engine (hybrid_recommender.py)
- Common Unified Recommendation Interface (recommend.py)
- Leak-Free Model Evaluation & Ranking Metrics (evaluate.py)
- Reproducible Training Pipeline (train.py)
"""

from .data_preprocessing import DataLoader, Preprocessor
from .content_based import ContentBasedRecommender
from .collaborative_filtering import ItemCollaborativeRecommender
from .hybrid_recommender import HybridRecommender
from .recommend import RecommenderSystem, get_recommendations
from .evaluate import Evaluator
from .interactions import (
    RATING_STRENGTHS,
    ACTION_STRENGTHS,
    VIEW_DURATION_THRESHOLDS,
    get_rating_weight,
    get_viewing_action_and_weight
)

__all__ = [
    "DataLoader",
    "Preprocessor",
    "ContentBasedRecommender",
    "ItemCollaborativeRecommender",
    "HybridRecommender",
    "RecommenderSystem",
    "get_recommendations",
    "Evaluator",
    "RATING_STRENGTHS",
    "ACTION_STRENGTHS",
    "VIEW_DURATION_THRESHOLDS",
    "get_rating_weight",
    "get_viewing_action_and_weight"
]

