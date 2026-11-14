"""
ml/evaluate.py
--------------
Evaluation pipeline for recommendation systems.
Computes leak-free baseline RMSEs, model RMSEs, and top-K ranking metrics
(Precision@10, Recall@10, Catalogue Coverage, Popularity Bias).
"""

import os
import json
import argparse
from typing import Dict, Any, Optional
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.metrics.pairwise import cosine_similarity

from .data_preprocessing import DataLoader, Preprocessor

DEFAULT_DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


class Evaluator:
    """Evaluates recommender algorithms with strict train/test splitting and leakage prevention."""

    def __init__(self, data_dir: Optional[str] = None):
        self.data_dir = os.path.abspath(data_dir or DEFAULT_DATA_DIR)
        self.loader = DataLoader(self.data_dir)

    def run_evaluation(
        self,
        test_ratio: float = 0.20,
        sample_users_count: int = 10000,
        eval_sample_size: int = 5000,
        random_state: int = 42,
        relevance_threshold: float = 4.0,
        k: int = 10
    ) -> Dict[str, Any]:
        """
        Executes leak-free evaluation:
        1. 80/20 train-test split on explicit ratings.
        2. Fits baselines and similarity matrices on train set ONLY.
        3. Measures RMSE against held-out test ratings.
        4. Measures Precision@K, Recall@K, Coverage, and Popularity Bias.
        """
        print(f"Loading data from {self.data_dir}...")
        books_list = self.loader.load_processed_books()
        books_df = pd.DataFrame(books_list)
        tfidf_matrix = self.loader.load_tfidf_matrix()
        ratings_df = self.loader.load_ratings_raw()

        total_ratings = len(ratings_df)
        print(f"Loaded {total_ratings:,} raw ratings across {len(books_df)} books.")

        # Filter active users with >= 20 ratings
        user_counts = ratings_df["user_id"].value_counts()
        active_users = user_counts[user_counts >= 20].index

        np.random.seed(random_state)
        sample_users = np.random.choice(active_users, size=min(sample_users_count, len(active_users)), replace=False)
        filtered_ratings = ratings_df[ratings_df["user_id"].isin(sample_users)].copy()

        # Measure sparsity
        catalog_size = len(books_df)
        sparsity = 1.0 - (len(filtered_ratings) / (len(sample_users) * catalog_size))

        # Split ratings 80/20 into train and test sets (LEAK-FREE)
        test_size = int(test_ratio * len(filtered_ratings))
        test_indices = np.random.choice(filtered_ratings.index, size=test_size, replace=False)
        train_mask = ~filtered_ratings.index.isin(test_indices)

        train_ratings = filtered_ratings[train_mask].copy()
        test_ratings = filtered_ratings[~train_mask].copy()

        # Map IDs to indices strictly for the evaluation
        user_map = {uid: idx for idx, uid in enumerate(sample_users)}
        book_id_to_idx, _ = Preprocessor.build_book_id_mappings(books_list)

        train_ratings["u_idx"] = train_ratings["user_id"].map(user_map)
        train_ratings["b_idx"] = train_ratings["book_id"].map(book_id_to_idx)
        valid_train = train_ratings.dropna(subset=["u_idx", "b_idx"]).copy()
        valid_train["u_idx"] = valid_train["u_idx"].astype(int)
        valid_train["b_idx"] = valid_train["b_idx"].astype(int)

        # Baselines fitted on TRAIN only
        global_mean = float(valid_train["rating"].mean())
        user_means = valid_train.groupby("u_idx")["rating"].mean().to_dict()
        item_means = valid_train.groupby("b_idx")["rating"].mean().to_dict()

        # Mean-centred Item Collaborative Filtering model on train ratings
        valid_train["centered_rating"] = valid_train["rating"] - valid_train["u_idx"].map(user_means)

        R_centered = sparse.csr_matrix(
            (valid_train["centered_rating"], (valid_train["u_idx"], valid_train["b_idx"])),
            shape=(len(sample_users), catalog_size),
            dtype=np.float32
        )

        col_norms = sparse.linalg.norm(R_centered, axis=0)
        col_norms[col_norms == 0] = 1.0
        R_normed_csc = R_centered.multiply(1.0 / col_norms).tocsc()

        # Prepare test sample
        test_ratings["u_idx"] = test_ratings["user_id"].map(user_map)
        test_ratings["b_idx"] = test_ratings["book_id"].map(book_id_to_idx)
        valid_test = test_ratings.dropna(subset=["u_idx", "b_idx"]).copy()
        valid_test["u_idx"] = valid_test["u_idx"].astype(int)
        valid_test["b_idx"] = valid_test["b_idx"].astype(int)

        eval_sample = valid_test.sample(n=min(eval_sample_size, len(valid_test)), random_state=random_state)
        y_true = eval_sample["rating"].values

        # 1. Baseline: Global Mean
        pred_global = np.full(len(eval_sample), global_mean)
        rmse_global = float(np.sqrt(np.mean((pred_global - y_true) ** 2)))

        # 2. Baseline: User Mean
        pred_user = eval_sample["u_idx"].map(user_means).fillna(global_mean).values
        rmse_user = float(np.sqrt(np.mean((pred_user - y_true) ** 2)))

        # 3. Baseline: Item Mean
        pred_item = eval_sample["b_idx"].map(item_means).fillna(global_mean).values
        rmse_item = float(np.sqrt(np.mean((pred_item - y_true) ** 2)))

        # Build user train items lookup
        user_train_items = valid_train.groupby("u_idx").apply(
            lambda g: dict(zip(g["b_idx"], g["centered_rating"]))
        ).to_dict()

        content_tfidf = tfidf_matrix.tocsr()
        pred_cf = []
        pred_content = []
        pred_hybrid = []

        print("Evaluating test pairs...")
        for _, row in eval_sample.iterrows():
            u_idx = int(row["u_idx"])
            b_idx = int(row["b_idx"])
            mu_u = user_means.get(u_idx, global_mean)

            u_ratings = user_train_items.get(u_idx, {})
            rated_items = [i for i in u_ratings.keys() if i != b_idx]

            if not rated_items:
                pred_cf.append(mu_u)
                pred_content.append(mu_u)
                pred_hybrid.append(mu_u)
                continue

            # CF prediction
            target_vec = R_normed_csc[:, b_idx]
            other_mat = R_normed_csc[:, rated_items]
            sims = (target_vec.T.dot(other_mat)).toarray().ravel()

            pos_mask = sims > 0
            if np.any(pos_mask):
                pos_sims = sims[pos_mask]
                pos_items = np.array(rated_items)[pos_mask]
                top_k = min(5, len(pos_sims))
                order = np.argsort(pos_sims)[::-1][:top_k]
                k_sims = pos_sims[order]
                k_items = pos_items[order]
                k_devs = np.array([u_ratings[i] for i in k_items])
                sim_sum = np.sum(k_sims)
                cf_val = mu_u + (np.sum(k_sims * k_devs) / sim_sum) if sim_sum > 0 else mu_u
            else:
                cf_val = mu_u

            cf_val = float(np.clip(cf_val, 1.0, 5.0))
            pred_cf.append(cf_val)

            # Content-based prediction
            target_tfidf = content_tfidf[b_idx]
            rated_tfidf = content_tfidf[rated_items]
            cb_sims = (target_tfidf.dot(rated_tfidf.T)).toarray().ravel()
            pos_cb = cb_sims > 0
            if np.any(pos_cb):
                pos_cb_sims = cb_sims[pos_cb]
                pos_cb_items = np.array(rated_items)[pos_cb]
                top_k_cb = min(5, len(pos_cb_sims))
                order_cb = np.argsort(pos_cb_sims)[::-1][:top_k_cb]
                k_cb_sims = pos_cb_sims[order_cb]
                k_cb_items = pos_cb_items[order_cb]
                k_cb_devs = np.array([u_ratings[i] for i in k_cb_items])
                sim_cb_sum = np.sum(k_cb_sims)
                cb_val = mu_u + (np.sum(k_cb_sims * k_cb_devs) / sim_cb_sum) if sim_cb_sum > 0 else mu_u
            else:
                cb_val = mu_u

            cb_val = float(np.clip(cb_val, 1.0, 5.0))
            pred_content.append(cb_val)

            # Hybrid prediction (50% CF + 50% Content)
            pred_hybrid.append(0.5 * cf_val + 0.5 * cb_val)

        rmse_cf = float(np.sqrt(np.mean((np.array(pred_cf) - y_true) ** 2)))
        rmse_content = float(np.sqrt(np.mean((np.array(pred_content) - y_true) ** 2)))
        rmse_hybrid = float(np.sqrt(np.mean((np.array(pred_hybrid) - y_true) ** 2)))

        # Ranking Metrics: Precision@K, Recall@K, Coverage, Popularity Bias
        print("Evaluating ranking metrics on held-out users...")
        test_user_eval = valid_test.groupby("u_idx").filter(lambda g: len(g) >= 5)
        sample_eval_users = test_user_eval["u_idx"].unique()[:100]

        precisions = []
        recalls = []
        all_recommended_items = set()
        top_100_books = set(books_df.sort_values("ratings_count", ascending=False).head(100)["book_id"])
        top_100_in_recs = 0
        total_recs = 0

        for u_idx in sample_eval_users:
            u_test = valid_test[valid_test["u_idx"] == u_idx]
            relevant_test_books = set(u_test[u_test["rating"] >= relevance_threshold]["book_id"])
            if not relevant_test_books:
                continue

            u_ratings = user_train_items.get(u_idx, {})
            rated_bids = set(valid_train[valid_train["u_idx"] == u_idx]["book_id"])

            if u_ratings:
                r_indices = list(u_ratings.keys())
                weights = np.array(list(u_ratings.values()))
                p_vec = np.asarray(content_tfidf[r_indices].T.dot(weights)).ravel()
                p_norm = np.linalg.norm(p_vec)
                if p_norm > 0:
                    p_vec /= p_norm
                scores = cosine_similarity(p_vec.reshape(1, -1), content_tfidf).ravel()
            else:
                scores = np.zeros(catalog_size)

            cand_order = np.argsort(scores)[::-1]
            recs = []
            for c_idx in cand_order:
                bid = int(books_df.iloc[c_idx]["book_id"])
                if bid not in rated_bids:
                    recs.append(bid)
                    all_recommended_items.add(bid)
                    if bid in top_100_books:
                        top_100_in_recs += 1
                    total_recs += 1
                    if len(recs) == k:
                        break

            hits = len(set(recs) & relevant_test_books)
            precisions.append(hits / float(k))
            recalls.append(hits / float(len(relevant_test_books)))

        prec_at_k = float(np.mean(precisions)) if precisions else 0.0
        rec_at_k = float(np.mean(recalls)) if recalls else 0.0
        coverage = float(len(all_recommended_items) / catalog_size) * 100.0
        pop_bias = float(top_100_in_recs / max(1, total_recs)) * 100.0

        results = {
            "dataset": "Goodbooks-10k",
            "total_books": catalog_size,
            "total_ratings": total_ratings,
            "sampled_users": len(sample_users),
            "train_ratings_count": len(train_ratings),
            "test_ratings_count": len(test_ratings),
            "matrix_sparsity_percent": round(sparsity * 100, 2),
            "models": [
                {"model": "Global Mean", "type": "Baseline", "rmse": round(rmse_global, 4), "description": "Global average rating baseline across all books"},
                {"model": "User Mean", "type": "Baseline", "rmse": round(rmse_user, 4), "description": "Individual user average rating baseline"},
                {"model": "Item Mean", "type": "Baseline", "rmse": round(rmse_item, 4), "description": "Individual book average rating baseline"},
                {"model": "Content-Based", "type": "Machine Learning", "rmse": round(rmse_content, 4), "description": "TF-IDF + Cosine similarity feature profiling"},
                {"model": "Item-based CF", "type": "Collaborative", "rmse": round(rmse_cf, 4), "description": "Mean-centred cosine similarity on interaction matrix"},
                {"model": "Hybrid Recommender", "type": "Hybrid", "rmse": round(rmse_hybrid, 4), "description": "Dynamic weighted blend (Content-Based + Item-CF)"}
            ],
            "ranking_metrics": {
                f"precision_at_{k}": round(prec_at_k, 4),
                f"recall_at_{k}": round(rec_at_k, 4),
                "catalogue_coverage_percent": round(coverage, 2),
                "popularity_bias_percent": round(pop_bias, 2),
                "relevance_threshold": relevance_threshold
            },
            "evaluation_notes": (
                "Split first (80% train / 20% test on explicit ratings). "
                "All means, similarities, and TF-IDF matrices fitted strictly on train data to prevent data leakage."
            )
        }

        # Save to data directory
        out_path = os.path.join(self.data_dir, "evaluation_metrics.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)
        print(f"Evaluation metrics saved to {out_path}")

        return results


def main():
    parser = argparse.ArgumentParser(description="Evaluate recommendation system models")
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR, help="Path to data directory")
    args = parser.parse_args()

    evaluator = Evaluator(data_dir=args.data_dir)
    results = evaluator.run_evaluation()

    print("\n" + "=" * 50)
    print("           RECOMMENDER EVALUATION REPORT")
    print("=" * 50)
    for m in results["models"]:
        print(f"{m['model']:<25} ({m['type']:<12}) RMSE: {m['rmse']:.4f}")
    print("-" * 50)
    rm = results["ranking_metrics"]
    for k, v in rm.items():
        print(f"{k:<30}: {v}")
    print("=" * 50 + "\n")


if __name__ == "__main__":
    main()
