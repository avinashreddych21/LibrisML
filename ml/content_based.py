"""
ml/content_based.py
-------------------
Content-Based Recommendation Engine using TF-IDF feature representations,
mean-centred user profile vectors, and cosine similarity.
"""

from typing import List, Dict, Any, Optional, Set
import numpy as np
from scipy import sparse
from sklearn.metrics.pairwise import cosine_similarity

try:
    from .interactions import ACTION_STRENGTHS, get_rating_weight
except ImportError:
    ACTION_STRENGTHS = {"like": 1.2, "save": 1.0, "dislike": -1.5, "view_engaged": 0.4, "view_brief": 0.05, "purchase": 2.0}
    def get_rating_weight(r, m=3.5): return r - m


class ContentBasedRecommender:
    """
    Implements TF-IDF Content-Based Filtering with user profile vector construction.
    Supports explicit ratings (mean-centred), implicit interactions, and preference priors.
    """

    def __init__(
        self,
        books_list: List[Dict[str, Any]],
        tfidf_matrix: sparse.csr_matrix,
        book_id_to_idx: Dict[int, int],
        idx_to_book_id: Dict[int, int],
        top_similar_books: Optional[Dict[str, List[Dict[str, Any]]]] = None
    ):
        self.books_list = books_list
        self.books_dict = {b["book_id"]: b for b in books_list}
        self.tfidf_matrix = tfidf_matrix
        self.book_id_to_idx = book_id_to_idx
        self.idx_to_book_id = idx_to_book_id
        self.top_similar_books = top_similar_books or {}
        self.n_books = len(books_list)

    def build_user_profile_vector(
        self,
        ratings: Dict[int, float],
        interactions: Optional[List[Any]] = None,
        fav_genres: Optional[List[str]] = None,
        fav_authors: Optional[List[str]] = None
    ) -> Optional[np.ndarray]:
        """
        Builds a normalized user profile vector p in TF-IDF space:
        p = sum( (r_ui - mu_u) * T_i ) + sum( w_action * T_k ) + prior_vec
        """
        interactions = interactions or []
        fav_genres = fav_genres or []
        fav_authors = fav_authors or []

        if not ratings and not interactions and not fav_genres and not fav_authors:
            return None

        n_features = self.tfidf_matrix.shape[1]
        user_vector = np.zeros(n_features, dtype=np.float32)

        # 1. Ratings with mean-centering (Notebook cell 15)
        if ratings:
            if len(ratings) == 1:
                # Use global neutral baseline 3.5 for single-rating cold-start
                bid, r = list(ratings.items())[0]
                w = r - 3.5
                if bid in self.book_id_to_idx:
                    idx = self.book_id_to_idx[bid]
                    user_vector += (w * self.tfidf_matrix[idx].toarray().ravel())
            else:
                mean_r = float(np.mean(list(ratings.values())))
                for bid, r in ratings.items():
                    if bid in self.book_id_to_idx:
                        idx = self.book_id_to_idx[bid]
                        # Mean-centred weight: positive pulls toward, negative pushes away
                        w = r - mean_r
                        if w == 0.0:
                            if r >= 4.0:
                                w = 0.5
                            elif r <= 2.0:
                                w = -0.5
                        user_vector += (w * self.tfidf_matrix[idx].toarray().ravel())

        # 2. Interaction signals (likes, dislikes, purchases, views)
        for item in interactions:
            if isinstance(item, (list, tuple)) and len(item) >= 3:
                bid, weight = item[0], float(item[2])
            elif isinstance(item, dict):
                bid, weight = item["book_id"], float(item.get("weight", 1.0))
            else:
                continue

            if bid in self.book_id_to_idx:
                idx = self.book_id_to_idx[bid]
                # Scale interaction weight relative to rating deviation
                user_vector += (weight * 0.7 * self.tfidf_matrix[idx].toarray().ravel())

        # 3. Preference Prior from selected favorite genres & authors (cold-start onboarding)
        if fav_genres or fav_authors:
            matching_indices = []
            fav_authors_lower = [a.lower() for a in fav_authors]

            for b in self.books_list:
                match_weight = 0.0
                if any(fg in b["genres"] for fg in fav_genres):
                    match_weight += 1.0
                if any(fa in b["authors"].lower() for fa in fav_authors_lower):
                    match_weight += 1.5

                if match_weight > 0:
                    idx = self.book_id_to_idx[b["book_id"]]
                    matching_indices.append((idx, match_weight))

            if matching_indices:
                prior_vec = np.zeros(n_features, dtype=np.float32)
                for idx, mw in matching_indices[:50]:
                    prior_vec += (mw * self.tfidf_matrix[idx].toarray().ravel())
                prior_norm = np.linalg.norm(prior_vec)
                if prior_norm > 0:
                    prior_vec /= prior_norm
                    user_vector += (1.5 * prior_vec)

        # Normalize profile vector
        norm = np.linalg.norm(user_vector)
        if norm > 0:
            user_vector /= norm
            return user_vector
        return None

    def recommend(
        self,
        user_id: Optional[str] = None,
        ratings: Optional[Dict[int, float]] = None,
        interactions: Optional[List[Any]] = None,
        fav_genres: Optional[List[str]] = None,
        fav_authors: Optional[List[str]] = None,
        exclude_book_ids: Optional[Set[int]] = None,
        disliked_book_ids: Optional[Set[int]] = None,
        top_n: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Generates top_n Content-Based recommendations ranked by cosine similarity.
        Applies a content similarity penalty if books are closely similar to explicitly disliked items.
        """
        ratings = ratings or {}
        disliked_bids = set(disliked_book_ids or set())
        exclude_bids = set(exclude_book_ids or set()) | set(ratings.keys()) | disliked_bids

        user_vector = self.build_user_profile_vector(
            ratings=ratings,
            interactions=interactions,
            fav_genres=fav_genres,
            fav_authors=fav_authors
        )

        # Cold start fallback if user profile is empty
        if user_vector is None:
            return self._cold_start_popularity(exclude_bids, top_n)

        # Cosine similarity against all books
        scores = cosine_similarity(user_vector.reshape(1, -1), self.tfidf_matrix).ravel()

        # Apply negative feedback similarity penalty for books very similar to disliked books
        if disliked_bids:
            disliked_indices = [self.book_id_to_idx[bid] for bid in disliked_bids if bid in self.book_id_to_idx]
            if disliked_indices:
                disliked_mat = self.tfidf_matrix[disliked_indices]
                disliked_sims = cosine_similarity(self.tfidf_matrix, disliked_mat)
                max_disliked_sim = disliked_sims.max(axis=1)
                # Penalize candidates with > 0.35 similarity to any disliked book
                penalty = np.where(max_disliked_sim > 0.35, (max_disliked_sim - 0.35) * 0.40, 0.0)
                scores = np.maximum(0.0, scores - penalty)

        # Rank books by similarity descending
        ranked_indices = np.argsort(scores)[::-1]

        results = []
        for idx in ranked_indices:
            bid = self.idx_to_book_id[idx]
            if bid not in exclude_bids:
                book = self.books_dict[bid]
                sim_score = round(float(scores[idx]), 4)

                # Formulate explainability signals
                contributing_factors = []
                if fav_genres:
                    matched = [g for g in book["genres"] if g in fav_genres]
                    if matched:
                        contributing_factors.append(f"Favorite Genre '{matched[0]}'")

                if fav_authors:
                    for fa in fav_authors:
                        if fa.lower() in book["authors"].lower():
                            contributing_factors.append(f"Favorite Author '{fa}'")
                            break

                # Find most similar rated book for evidence
                best_rated_match = None
                best_sim = -1.0
                if ratings:
                    target_row = self.tfidf_matrix[idx]
                    for r_bid, r_val in ratings.items():
                        if r_val >= 3.5 and r_bid in self.book_id_to_idx:
                            r_idx = self.book_id_to_idx[r_bid]
                            r_sim = float(target_row.dot(self.tfidf_matrix[r_idx].T).toarray()[0][0])
                            if r_sim > best_sim:
                                best_sim = r_sim
                                best_rated_match = (self.books_dict[r_bid]["title"], r_val, round(r_sim, 2))

                if best_rated_match and best_sim > 0.15:
                    contributing_factors.append(
                        f"Similar to '{best_rated_match[0]}' you rated {best_rated_match[1]}/5 (similarity {best_rated_match[2]})"
                    )

                explanation = (
                    f"Content-Based Match (Cosine Similarity: {sim_score:.3f}). "
                    + (", ".join(contributing_factors) if contributing_factors else f"Matches your reading profile in {book['primary_genre']}.")
                )

                item = dict(book)
                item["algorithm"] = "Content-Based"
                item["score"] = sim_score
                item["score_type"] = "TF-IDF Cosine Similarity"
                item["explanation"] = explanation
                item["signals"] = {
                    "cosine_similarity": sim_score,
                    "contributing_factors": contributing_factors,
                    "primary_genre": book["primary_genre"]
                }
                results.append(item)
                if len(results) == top_n:
                    break

        return results

    def recommend_similar_to_book(
        self,
        book_id: int,
        exclude_book_ids: Optional[Set[int]] = None,
        top_n: int = 6
    ) -> List[Dict[str, Any]]:
        """Finds top similar books to a target book using precomputed or live TF-IDF similarity."""
        exclude_bids = set(exclude_book_ids or set())
        exclude_bids.add(book_id)

        target_bid_str = str(book_id)
        similar_items = self.top_similar_books.get(target_bid_str, [])

        recs = []
        if similar_items:
            for s in similar_items:
                s_bid = s["book_id"]
                if s_bid not in exclude_bids and s_bid in self.books_dict:
                    b = self.books_dict[s_bid]
                    item = dict(b)
                    item["algorithm"] = "Because You Liked"
                    item["score"] = round(float(s["similarity"]), 4)
                    item["score_type"] = "Content Cosine Similarity"
                    item["explanation"] = f"Similar to Book #{book_id} based on shared themes and genres."
                    item["signals"] = {"similarity": s["similarity"]}
                    recs.append(item)
                    if len(recs) == top_n:
                        break
            return recs

        # Fallback to computing on the fly if not in top_similar_books
        if book_id in self.book_id_to_idx:
            idx = self.book_id_to_idx[book_id]
            target_vec = self.tfidf_matrix[idx]
            sims = cosine_similarity(target_vec, self.tfidf_matrix).ravel()
            sims[idx] = -1.0
            order = np.argsort(sims)[::-1]
            for o_idx in order:
                s_bid = self.idx_to_book_id[o_idx]
                if s_bid not in exclude_bids:
                    b = self.books_dict[s_bid]
                    item = dict(b)
                    item["algorithm"] = "Because You Liked"
                    item["score"] = round(float(sims[o_idx]), 4)
                    item["score_type"] = "Content Cosine Similarity"
                    item["explanation"] = f"Similar to Book #{book_id} based on shared themes and genres."
                    item["signals"] = {"similarity": round(float(sims[o_idx]), 4)}
                    recs.append(item)
                    if len(recs) == top_n:
                        break
        return recs

    def _cold_start_popularity(self, exclude_bids: Set[int], top_n: int) -> List[Dict[str, Any]]:
        """Fallback to Bayesian Weighted Rating for cold-start users with no preferences."""
        eligible = [b for b in self.books_list if b["book_id"] not in exclude_bids]
        top_popular = sorted(eligible, key=lambda x: x["weighted_rating"], reverse=True)[:top_n]
        results = []
        for b in top_popular:
            item = dict(b)
            item["algorithm"] = "Popularity-Based"
            item["score"] = b["weighted_rating"]
            item["score_type"] = "Weighted Rating (WR)"
            item["explanation"] = "Cold-Start: You have not selected genres or rated books yet. Here are universally acclaimed books."
            item["signals"] = {"weighted_rating": b["weighted_rating"]}
            results.append(item)
        return results
