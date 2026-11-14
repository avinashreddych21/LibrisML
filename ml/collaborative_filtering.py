"""
ml/collaborative_filtering.py
-----------------------------
Item-Based Collaborative Filtering using mean-centred ratings,
sparse item-item cosine similarity, and k-nearest neighbour aggregation.
"""

from typing import List, Dict, Any, Optional, Set
import numpy as np
import pandas as pd
from scipy import sparse


class ItemCollaborativeRecommender:
    """
    Implements Item-Item Collaborative Filtering using user-centred ratings.
    Predicts: r_hat(u, i) = mu_u + [ sum_{j in N_k(i)} s_ij * (r_uj - mu_u) ] / [ sum_{j in N_k(i)} |s_ij| ]
    """

    def __init__(
        self,
        books_list: List[Dict[str, Any]],
        ratings_df: pd.DataFrame,
        book_id_to_idx: Dict[int, int],
        idx_to_book_id: Dict[int, int],
        k_neighbors: int = 5
    ):
        self.books_list = books_list
        self.books_dict = {b["book_id"]: b for b in books_list}
        self.book_id_to_idx = book_id_to_idx
        self.idx_to_book_id = idx_to_book_id
        self.k_neighbors = k_neighbors
        self.n_books = len(books_list)

        self._fit(ratings_df)

    def _fit(self, ratings_df: pd.DataFrame):
        """Builds user mappings and column-normalized centered interaction matrix."""
        unique_users = ratings_df["user_id"].unique()
        self.user_to_idx = {uid: idx for idx, uid in enumerate(unique_users)}
        self.n_users = len(unique_users)

        # Compute per-user means
        user_means_series = ratings_df.groupby("user_id")["rating"].mean()
        self.cf_user_means = user_means_series.to_dict()
        self.global_mean_rating = float(ratings_df["rating"].mean())

        # Build centered rating matrix
        df = ratings_df.copy()
        df["u_idx"] = df["user_id"].map(self.user_to_idx)
        df["b_idx"] = df["book_id"].map(self.book_id_to_idx)

        valid = df.dropna(subset=["u_idx", "b_idx"]).copy()
        valid["u_idx"] = valid["u_idx"].astype(int)
        valid["b_idx"] = valid["b_idx"].astype(int)
        valid["centered"] = valid["rating"] - valid["user_id"].map(self.cf_user_means)

        R_centered = sparse.csr_matrix(
            (valid["centered"], (valid["u_idx"], valid["b_idx"])),
            shape=(self.n_users, self.n_books),
            dtype=np.float32
        )

        # Column-normalize for cosine similarity: C^T C / (||c_i|| * ||c_j||)
        col_norms = sparse.linalg.norm(R_centered, axis=0)
        col_norms[col_norms == 0] = 1.0
        self.R_normed_csc = R_centered.multiply(1.0 / col_norms).tocsc()

    def predict_rating(
        self,
        user_ratings: Dict[int, float],
        target_book_id: int,
        user_mean: Optional[float] = None,
        k: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Predicts the rating for a specific target book using item-item similarity.
        """
        if target_book_id not in self.book_id_to_idx:
            return None

        k = k or self.k_neighbors
        target_idx = self.book_id_to_idx[target_book_id]

        if not user_ratings:
            return None

        u_mean = user_mean if user_mean is not None else float(np.mean(list(user_ratings.values())))

        rated_indices = [
            self.book_id_to_idx[bid]
            for bid in user_ratings.keys()
            if bid in self.book_id_to_idx and bid != target_book_id
        ]

        if not rated_indices:
            return None

        # Dot product of target item column with rated item columns
        target_col = self.R_normed_csc[:, target_idx]
        rated_cols = self.R_normed_csc[:, rated_indices]
        sims = (target_col.T.dot(rated_cols)).toarray().ravel()

        pos_mask = sims > 0
        if not np.any(pos_mask):
            return {
                "predicted_rating": u_mean,
                "neighbors_used": 0,
                "similarity_sum": 0.0,
                "top_neighbor": None
            }

        pos_sims = sims[pos_mask]
        pos_indices = np.array(rated_indices)[pos_mask]

        top_k = min(k, len(pos_sims))
        order = np.argsort(pos_sims)[::-1][:top_k]
        k_sims = pos_sims[order]
        k_indices = pos_indices[order]

        sim_sum = float(np.sum(k_sims))
        if sim_sum == 0:
            return {
                "predicted_rating": u_mean,
                "neighbors_used": 0,
                "similarity_sum": 0.0,
                "top_neighbor": None
            }

        user_deviations = [
            (user_ratings[self.idx_to_book_id[idx]] - u_mean)
            for idx in k_indices
        ]

        weighted_dev = float(np.sum(k_sims * np.array(user_deviations)))
        pred_rating = u_mean + (weighted_dev / sim_sum)
        pred_rating = float(np.clip(pred_rating, 1.0, 5.0))

        top_neighbor_bid = self.idx_to_book_id[k_indices[0]]
        top_neighbor_book = self.books_dict[top_neighbor_bid]

        return {
            "predicted_rating": round(pred_rating, 2),
            "neighbors_used": int(top_k),
            "similarity_sum": round(sim_sum, 3),
            "top_neighbor": {
                "book_id": top_neighbor_bid,
                "title": top_neighbor_book["title"],
                "rating": user_ratings[top_neighbor_bid],
                "similarity": round(float(k_sims[0]), 3)
            }
        }

    def recommend(
        self,
        user_ratings: Dict[int, float],
        exclude_book_ids: Optional[Set[int]] = None,
        top_n: int = 10,
        k: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Recommends top_n books using Item-Based Collaborative Filtering.
        """
        k = k or self.k_neighbors
        exclude_bids = set(exclude_book_ids or set()) | set(user_ratings.keys())

        # If user has fewer than 2 ratings, collaborative filtering lacks overlap
        if len(user_ratings) < 2:
            return []

        user_mean = float(np.mean(list(user_ratings.values())))
        rated_bids = list(user_ratings.keys())
        rated_indices = [self.book_id_to_idx[bid] for bid in rated_bids if bid in self.book_id_to_idx]

        if not rated_indices:
            return []

        user_deviations = {
            self.book_id_to_idx[bid]: (user_ratings[bid] - user_mean)
            for bid in rated_bids if bid in self.book_id_to_idx
        }

        # Submatrix for rated books: (Users x RatedItems)
        rated_submat = self.R_normed_csc[:, rated_indices]

        # Candidate books: all books not in exclude_bids
        all_candidate_indices = [
            idx for idx in range(self.n_books)
            if self.idx_to_book_id[idx] not in exclude_bids
        ]

        if not all_candidate_indices:
            return []

        cand_submat = self.R_normed_csc[:, all_candidate_indices]

        # Matrix multiply: (Candidates x RatedItems) similarity matrix
        sim_mat = (cand_submat.T.dot(rated_submat)).toarray()

        pred_scores = {}
        contributing_cf = {}

        for i, c_idx in enumerate(all_candidate_indices):
            sims = sim_mat[i]
            pos_mask = sims > 0
            if np.any(pos_mask):
                pos_sims = sims[pos_mask]
                pos_indices = np.array(rated_indices)[pos_mask]

                top_k = min(k, len(pos_sims))
                order = np.argsort(pos_sims)[::-1][:top_k]
                k_sims = pos_sims[order]
                k_indices = pos_indices[order]

                sim_sum = float(np.sum(k_sims))
                if sim_sum > 0:
                    weighted_dev = np.sum([k_sims[p] * user_deviations[k_indices[p]] for p in range(top_k)])
                    pred_rating = user_mean + (weighted_dev / sim_sum)
                    pred_rating = float(np.clip(pred_rating, 1.0, 5.0))

                    pred_scores[c_idx] = pred_rating

                    top_neighbor_bid = self.idx_to_book_id[k_indices[0]]
                    top_neighbor_book = self.books_dict[top_neighbor_bid]
                    contributing_cf[c_idx] = {
                        "neighbor_title": top_neighbor_book["title"],
                        "neighbor_rating": user_ratings[top_neighbor_bid],
                        "similarity": round(float(k_sims[0]), 3),
                        "num_neighbors": int(top_k)
                    }

        sorted_candidates = sorted(pred_scores.items(), key=lambda x: x[1], reverse=True)
        results = []

        for idx, pred_r in sorted_candidates[:top_n]:
            bid = self.idx_to_book_id[idx]
            book = self.books_dict[bid]
            info = contributing_cf.get(idx, {})

            explanation = (
                f"Collaborative Filtering: Predicted Rating {pred_r:.2f} / 5.0. "
                f"Correlated with '{info.get('neighbor_title', 'other books')}' you rated {info.get('neighbor_rating', 5)}/5 "
                f"(Item-Item similarity: {info.get('similarity', 0.5):.2f})."
            )

            item = dict(book)
            item["algorithm"] = "Collaborative Filtering"
            item["score"] = round(pred_r, 2)
            item["score_type"] = "Predicted Rating (1-5)"
            item["explanation"] = explanation
            item["signals"] = {
                "predicted_rating": round(pred_r, 2),
                "user_mean_rating": round(user_mean, 2),
                "correlated_book": info.get("neighbor_title"),
                "correlated_rating": info.get("neighbor_rating"),
                "similarity_weight": info.get("similarity")
            }
            results.append(item)

        return results
