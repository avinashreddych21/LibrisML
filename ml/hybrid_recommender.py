"""
ml/hybrid_recommender.py
------------------------
Hybrid Recommendation Engine combining Content-Based and Collaborative Filtering
signals with a tunable blending weight (alpha).
"""

from typing import List, Dict, Any, Optional, Set
import numpy as np
from .content_based import ContentBasedRecommender
from .collaborative_filtering import ItemCollaborativeRecommender


class HybridRecommender:
    """
    Blends Content-Based Filtering (TF-IDF Cosine Similarity) and Item-Item Collaborative
    Filtering (Predicted Rating) using normalized score aggregation:
    Hybrid = alpha * Norm(Content) + (1 - alpha) * Norm(Collaborative)
    """

    def __init__(
        self,
        books_list: List[Dict[str, Any]],
        content_recommender: ContentBasedRecommender,
        collaborative_recommender: ItemCollaborativeRecommender,
        default_alpha: float = 0.5
    ):
        self.books_list = books_list
        self.books_dict = {b["book_id"]: b for b in books_list}
        self.cb = content_recommender
        self.cf = collaborative_recommender
        self.default_alpha = default_alpha

    def recommend(
        self,
        user_ratings: Dict[int, float],
        user_id: Optional[str] = None,
        interactions: Optional[List[Any]] = None,
        fav_genres: Optional[List[str]] = None,
        fav_authors: Optional[List[str]] = None,
        exclude_book_ids: Optional[Set[int]] = None,
        disliked_book_ids: Optional[Set[int]] = None,
        alpha: Optional[float] = None,
        top_n: int = 10,
        candidate_pool_size: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Combines CB and CF candidates with normalized score fusion.
        """
        if alpha is None:
            alpha = self.default_alpha
        alpha = float(np.clip(alpha, 0.0, 1.0))

        user_ratings = user_ratings or {}
        fav_genres = fav_genres or []
        fav_authors = fav_authors or []
        disliked_bids = set(disliked_book_ids or set())
        exclude_bids = set(exclude_book_ids or set()) | set(user_ratings.keys()) | disliked_bids

        # Complete cold start -> Popularity
        if not user_ratings and not fav_genres and not fav_authors and not interactions:
            return self.cb._cold_start_popularity(exclude_bids, top_n)

        # Candidate generation from Content-Based
        cb_candidates = self.cb.recommend(
            user_id=user_id,
            ratings=user_ratings,
            interactions=interactions,
            fav_genres=fav_genres,
            fav_authors=fav_authors,
            exclude_book_ids=exclude_bids,
            disliked_book_ids=disliked_bids,
            top_n=candidate_pool_size
        )
        cb_dict = {b["book_id"]: float(b["score"]) for b in cb_candidates}

        # Candidate generation from Collaborative Filtering
        cf_candidates = self.cf.recommend(
            user_ratings=user_ratings,
            exclude_book_ids=exclude_bids,
            top_n=candidate_pool_size
        )
        cf_dict = {b["book_id"]: float(b["score"]) for b in cf_candidates}

        # If CF produced no candidates (cold start on ratings), return Content-Based directly
        if not cf_dict:
            for item in cb_candidates[:top_n]:
                item["explanation"] = f"Hybrid Cold-Start (Content Fallback): {item['explanation']}"
            return cb_candidates[:top_n]

        # Normalization of Content-Based scores to [0, 1]
        cb_vals = list(cb_dict.values())
        min_cb, max_cb = (min(cb_vals), max(cb_vals)) if cb_vals else (0.0, 1.0)
        cb_range = max_cb - min_cb if max_cb > min_cb else 1.0

        # Normalization of CF predicted ratings (1 to 5 stars) to [0, 1]
        # norm_cf = (r - 1.0) / 4.0
        combined_bids = set(cb_dict.keys()) | set(cf_dict.keys())
        scored_books = []

        for bid in combined_bids:
            if bid in exclude_bids:
                continue
            book = self.books_dict.get(bid)
            if not book:
                continue

            # Normalized CB score
            if bid in cb_dict:
                norm_cb = (cb_dict[bid] - min_cb) / cb_range
            else:
                # Baseline content floor for CF-only items
                norm_cb = 0.20

            # Normalized CF score
            if bid in cf_dict:
                norm_cf = float(np.clip((cf_dict[bid] - 1.0) / 4.0, 0.0, 1.0))
            else:
                # Fallback to book's normalized global average rating
                norm_cf = float(np.clip((book["average_rating"] - 1.0) / 4.0, 0.0, 1.0))

            # Linear Hybrid Combination
            hybrid_score = (alpha * norm_cb) + ((1.0 - alpha) * norm_cf)

            explanation = (
                f"Hybrid Recommender: Score {hybrid_score:.2f} combining {int(alpha * 100)}% Content-Based "
                f"(score {norm_cb:.2f}) and {int((1.0 - alpha) * 100)}% Collaborative Filtering (score {norm_cf:.2f})."
            )

            item = dict(book)
            item["algorithm"] = "Hybrid Recommender"
            item["score"] = round(hybrid_score, 3)
            item["score_type"] = "Hybrid Score (0-1)"
            item["explanation"] = explanation
            item["signals"] = {
                "hybrid_score": round(hybrid_score, 3),
                "content_score_norm": round(norm_cb, 3),
                "collaborative_score_norm": round(norm_cf, 3),
                "alpha_weight": alpha
            }
            scored_books.append(item)

        scored_books.sort(key=lambda x: x["score"], reverse=True)
        return scored_books[:top_n]
