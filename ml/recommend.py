"""
ml/recommend.py
---------------
Unified recommendation interface providing access to Popularity-Based,
Content-Based, Collaborative Filtering, and Hybrid recommendation algorithms.
"""

from typing import List, Dict, Any, Optional, Set
import os

from .data_preprocessing import DataLoader, Preprocessor
from .content_based import ContentBasedRecommender
from .collaborative_filtering import ItemCollaborativeRecommender
from .hybrid_recommender import HybridRecommender

DEFAULT_DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


class RecommenderSystem:
    """
    Core Recommendation System holding loaded data, feature matrices,
    and sub-recommender model instances.
    """

    def __init__(self, data_dir: Optional[str] = None):
        self.data_dir = os.path.abspath(data_dir or DEFAULT_DATA_DIR)
        self.loader = DataLoader(self.data_dir)

        # 1. Load processed books metadata
        self.books_list = self.loader.load_processed_books()
        self.books_dict = {b["book_id"]: b for b in self.books_list}
        self.book_id_to_idx, self.idx_to_book_id = Preprocessor.build_book_id_mappings(self.books_list)
        self.n_books = len(self.books_list)

        # 2. Load TF-IDF matrix
        self.tfidf_matrix = self.loader.load_tfidf_matrix()

        # 3. Load top similar books
        try:
            self.top_similar_books = self.loader.load_top_similar_books()
        except Exception:
            self.top_similar_books = {}

        # 4. Load ratings sample for collaborative filtering
        self.ratings_df = self.loader.load_ratings_sample()

        # 5. Instantiate component recommendation models
        self.content_recommender = ContentBasedRecommender(
            books_list=self.books_list,
            tfidf_matrix=self.tfidf_matrix,
            book_id_to_idx=self.book_id_to_idx,
            idx_to_book_id=self.idx_to_book_id,
            top_similar_books=self.top_similar_books
        )

        self.collaborative_recommender = ItemCollaborativeRecommender(
            books_list=self.books_list,
            ratings_df=self.ratings_df,
            book_id_to_idx=self.book_id_to_idx,
            idx_to_book_id=self.idx_to_book_id,
            k_neighbors=5
        )

        self.hybrid_recommender = HybridRecommender(
            books_list=self.books_list,
            content_recommender=self.content_recommender,
            collaborative_recommender=self.collaborative_recommender,
            default_alpha=0.5
        )

    def get_book(self, book_id: int) -> Optional[Dict[str, Any]]:
        return self.books_dict.get(book_id)

    # 1. Popularity Baseline
    def recommend_popularity(
        self,
        exclude_book_ids: Optional[Set[int]] = None,
        genre: Optional[str] = None,
        top_n: int = 10
    ) -> List[Dict[str, Any]]:
        exclude_bids = set(exclude_book_ids or set())
        candidates = self.books_list

        if genre and genre.lower() != "all":
            g = genre.lower().strip()
            candidates = [
                b for b in candidates
                if any(g in bg.lower() for bg in b["genres"]) or g in b["primary_genre"].lower()
            ]

        eligible = [b for b in candidates if b["book_id"] not in exclude_bids]
        top_popular = sorted(eligible, key=lambda x: x["weighted_rating"], reverse=True)[:top_n]

        results = []
        for b in top_popular:
            item = dict(b)
            item["algorithm"] = "Popularity-Based"
            item["score"] = b["weighted_rating"]
            item["score_type"] = "Weighted Rating (WR)"
            item["explanation"] = (
                f"Popularity Baseline: Weighted rating of {b['weighted_rating']:.2f} "
                f"calculated from {b['ratings_count']:,} Goodreads ratings with Bayesian shrinkage."
            )
            item["signals"] = {
                "average_rating": b["average_rating"],
                "ratings_count": b["ratings_count"],
                "weighted_score": b["weighted_rating"],
                "weighted_rating": b["weighted_rating"]
            }
            results.append(item)
        return results

    # 2. Content-Based
    def recommend_content(
        self,
        user_ratings: Optional[Dict[int, float]] = None,
        interactions: Optional[List[Any]] = None,
        fav_genres: Optional[List[str]] = None,
        fav_authors: Optional[List[str]] = None,
        exclude_book_ids: Optional[Set[int]] = None,
        disliked_book_ids: Optional[Set[int]] = None,
        top_n: int = 10
    ) -> List[Dict[str, Any]]:
        return self.content_recommender.recommend(
            ratings=user_ratings,
            interactions=interactions,
            fav_genres=fav_genres,
            fav_authors=fav_authors,
            exclude_book_ids=exclude_book_ids,
            disliked_book_ids=disliked_book_ids,
            top_n=top_n
        )

    # 3. Collaborative Filtering
    def recommend_collaborative(
        self,
        user_ratings: Dict[int, float],
        exclude_book_ids: Optional[Set[int]] = None,
        top_n: int = 10
    ) -> List[Dict[str, Any]]:
        recs = self.collaborative_recommender.recommend(
            user_ratings=user_ratings,
            exclude_book_ids=exclude_book_ids,
            top_n=top_n
        )
        # If user has fewer than 2 ratings, fallback gracefully to Content-Based
        if not recs:
            content_fallback = self.content_recommender.recommend(
                ratings=user_ratings,
                exclude_book_ids=exclude_book_ids,
                top_n=top_n
            )
            for item in content_fallback:
                item["explanation"] = "Collaborative Filtering Cold-Start: Insufficient rating history (requires at least 2 ratings). Showing personalized content fallback."
            return content_fallback
        return recs

    # 4. Hybrid
    def recommend_hybrid(
        self,
        user_ratings: Dict[int, float],
        interactions: Optional[List[Any]] = None,
        fav_genres: Optional[List[str]] = None,
        fav_authors: Optional[List[str]] = None,
        exclude_book_ids: Optional[Set[int]] = None,
        disliked_book_ids: Optional[Set[int]] = None,
        alpha: float = 0.5,
        top_n: int = 10
    ) -> List[Dict[str, Any]]:
        return self.hybrid_recommender.recommend(
            user_ratings=user_ratings,
            interactions=interactions,
            fav_genres=fav_genres,
            fav_authors=fav_authors,
            exclude_book_ids=exclude_book_ids,
            disliked_book_ids=disliked_book_ids,
            alpha=alpha,
            top_n=top_n
        )

    # 5. Item-Item Similar (Because You Liked)
    def recommend_because_you_liked(
        self,
        book_id: int,
        exclude_book_ids: Optional[Set[int]] = None,
        top_n: int = 6
    ) -> Dict[str, Any]:
        target_book = self.get_book(book_id) or self.books_list[0]
        recs = self.content_recommender.recommend_similar_to_book(
            book_id=target_book["book_id"],
            exclude_book_ids=exclude_book_ids,
            top_n=top_n
        )
        return {
            "source_book": target_book,
            "recommendations": recs
        }

    # 6. Serendipity / Discover New
    def recommend_discover_new(
        self,
        user_ratings: Optional[Dict[int, float]] = None,
        fav_genres: Optional[List[str]] = None,
        exclude_book_ids: Optional[Set[int]] = None,
        top_n: int = 6
    ) -> List[Dict[str, Any]]:
        ratings = user_ratings or {}
        exclude_bids = set(exclude_book_ids or set()) | set(ratings.keys())

        explored_genres = set(fav_genres or [])
        for bid in ratings.keys():
            b = self.get_book(bid)
            if b:
                explored_genres.update(b["genres"])

        all_genres = [
            "Science Fiction", "Fantasy", "Romance", "Mystery & Thriller", "Classics",
            "History & Biography", "Philosophy & Psychology", "Horror", "Comics & Graphic Novels"
        ]
        unexplored = [g for g in all_genres if g not in explored_genres]
        if not unexplored:
            unexplored = all_genres

        results = []
        for g in unexplored:
            sub = [b for b in self.books_list if g in b["genres"] and b["book_id"] not in exclude_bids]
            if sub:
                best_book = max(sub, key=lambda x: x["weighted_rating"])
                item = dict(best_book)
                item["algorithm"] = "Serendipity & Exploration"
                item["score"] = best_book["weighted_rating"]
                item["score_type"] = "Weighted Rating"
                item["explanation"] = f"Expand your horizons: Acclaimed {g} title outside your regular reading history."
                results.append(item)
                if len(results) == top_n:
                    break
        return results

    # Main Dispatcher
    def get_recommendations(
        self,
        method: str = "hybrid",
        user_ratings: Optional[Dict[int, float]] = None,
        interactions: Optional[List[Any]] = None,
        fav_genres: Optional[List[str]] = None,
        fav_authors: Optional[List[str]] = None,
        exclude_book_ids: Optional[Set[int]] = None,
        alpha: float = 0.5,
        genre: Optional[str] = None,
        book_id: Optional[int] = None,
        top_n: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Unified dispatch method for all recommendation algorithms.
        """
        m = method.lower().strip()
        if m in ("popularity", "popular"):
            return self.recommend_popularity(exclude_book_ids=exclude_book_ids, genre=genre, top_n=top_n)
        elif m in ("content", "content_based", "content-based"):
            return self.recommend_content(
                user_ratings=user_ratings,
                interactions=interactions,
                fav_genres=fav_genres,
                fav_authors=fav_authors,
                exclude_book_ids=exclude_book_ids,
                top_n=top_n
            )
        elif m in ("collaborative", "cf", "collab"):
            return self.recommend_collaborative(
                user_ratings=user_ratings or {},
                exclude_book_ids=exclude_book_ids,
                top_n=top_n
            )
        elif m in ("hybrid", "default"):
            return self.recommend_hybrid(
                user_ratings=user_ratings or {},
                interactions=interactions,
                fav_genres=fav_genres,
                fav_authors=fav_authors,
                exclude_book_ids=exclude_book_ids,
                alpha=alpha,
                top_n=top_n
            )
        elif m in ("because_you_liked", "similar"):
            if book_id is None and user_ratings:
                book_id = max(user_ratings.items(), key=lambda x: x[1])[0]
            res = self.recommend_because_you_liked(
                book_id=book_id or self.books_list[0]["book_id"],
                exclude_book_ids=exclude_book_ids,
                top_n=top_n
            )
            return res["recommendations"]
        elif m in ("discover_new", "serendipity"):
            return self.recommend_discover_new(
                user_ratings=user_ratings,
                fav_genres=fav_genres,
                exclude_book_ids=exclude_book_ids,
                top_n=top_n
            )
        else:
            raise ValueError(f"Unknown recommendation method '{method}'. Valid options: popularity, content, collaborative, hybrid, because_you_liked, discover_new")


# Global singleton instance for convenient functional usage
_system_instance: Optional[RecommenderSystem] = None


def get_system(data_dir: Optional[str] = None) -> RecommenderSystem:
    global _system_instance
    if _system_instance is None:
        _system_instance = RecommenderSystem(data_dir=data_dir)
    return _system_instance


def get_recommendations(
    user_id: Optional[str] = None,
    method: str = "hybrid",
    user_ratings: Optional[Dict[int, float]] = None,
    interactions: Optional[List[Any]] = None,
    fav_genres: Optional[List[str]] = None,
    fav_authors: Optional[List[str]] = None,
    exclude_book_ids: Optional[Set[int]] = None,
    alpha: float = 0.5,
    top_n: int = 10,
    data_dir: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Public API function for generating recommendations through the common interface.
    """
    system = get_system(data_dir=data_dir)
    return system.get_recommendations(
        method=method,
        user_ratings=user_ratings,
        interactions=interactions,
        fav_genres=fav_genres,
        fav_authors=fav_authors,
        exclude_book_ids=exclude_book_ids,
        alpha=alpha,
        top_n=top_n
    )
