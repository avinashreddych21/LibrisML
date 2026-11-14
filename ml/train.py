"""
ml/train.py
-----------
Full offline model training, feature generation, artifact precomputation,
and evaluation pipeline.
"""

import os
import time
import json
import argparse
from typing import Optional
import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .data_preprocessing import DataLoader, Preprocessor
from .evaluate import Evaluator

DEFAULT_DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def train_pipeline(data_dir: Optional[str] = None, max_tfidf_features: int = 6000):
    start_time = time.time()
    data_dir = os.path.abspath(data_dir or DEFAULT_DATA_DIR)
    print(f"=== Starting ML Training Pipeline in {data_dir} ===")

    loader = DataLoader(data_dir)
    preprocessor = Preprocessor(data_dir)

    # 1. Clean & process books metadata
    print("[1/5] Processing books metadata, genres, and Bayesian weighted ratings...")
    raw_books = loader.load_books_raw()
    tags_df, book_tags_df = loader.load_tags_raw()
    books_df = preprocessor.process_books_metadata(raw_books, tags_df, book_tags_df)

    # Export books_processed.json
    books_export = []
    for _, r in books_df.iterrows():
        books_export.append({
            "book_id": int(r["book_id"]),
            "goodreads_book_id": int(r["goodreads_book_id"]),
            "title": str(r["title"]),
            "authors": str(r["authors"]),
            "original_publication_year": int(r["original_publication_year"]),
            "average_rating": float(r["average_rating"]),
            "ratings_count": int(r["ratings_count"]),
            "weighted_rating": float(r["weighted_rating"]),
            "primary_genre": str(r["primary_genre"]),
            "genres": list(r["genres"]),
            "tags": list(r["tags"]),
            "image_url": str(r.get("image_url", "")),
            "small_image_url": str(r.get("small_image_url", ""))
        })

    books_json_path = os.path.join(data_dir, "books_processed.json")
    with open(books_json_path, "w", encoding="utf-8") as f:
        json.dump(books_export, f, indent=2)
    print(f"Saved {len(books_export)} processed books to {books_json_path}")

    # 2. Fit TF-IDF Vectorizer
    print("[2/5] Fitting TF-IDF Vectorizer on feature text...")
    tfidf = TfidfVectorizer(max_features=max_tfidf_features, stop_words="english", ngram_range=(1, 2))
    tfidf_matrix = tfidf.fit_transform(books_df["feature_text"])
    tfidf_path = os.path.join(data_dir, "tfidf_matrix.npz")
    sparse.save_npz(tfidf_path, tfidf_matrix)
    print(f"Saved TF-IDF matrix shape {tfidf_matrix.shape} to {tfidf_path}")

    # 3. Precompute top 20 similar books per item
    print("[3/5] Precomputing top 20 similar books per item...")
    top_similar = {}
    batch_size = 500
    n_books = tfidf_matrix.shape[0]

    for start_idx in range(0, n_books, batch_size):
        end_idx = min(start_idx + batch_size, n_books)
        sim_batch = cosine_similarity(tfidf_matrix[start_idx:end_idx], tfidf_matrix)
        for i in range(sim_batch.shape[0]):
            book_idx = start_idx + i
            book_id = int(books_df.iloc[book_idx]["book_id"])
            scores = sim_batch[i]
            scores[book_idx] = -1.0  # exclude self
            top_indices = np.argsort(scores)[::-1][:20]
            top_similar[str(book_id)] = [
                {
                    "book_id": int(books_df.iloc[idx]["book_id"]),
                    "similarity": round(float(scores[idx]), 4)
                }
                for idx in top_indices if scores[idx] > 0
            ]

    similar_path = os.path.join(data_dir, "top_similar_books.json")
    with open(similar_path, "w", encoding="utf-8") as f:
        json.dump(top_similar, f)
    print(f"Saved top 20 similarities for {len(top_similar)} books to {similar_path}")

    # 4. Filter ratings and save sample for collaborative filtering
    print("[4/5] Filtering active ratings sample for collaborative filtering...")
    ratings_df = loader.load_ratings_raw()
    user_counts = ratings_df["user_id"].value_counts()
    active_users = user_counts[user_counts >= 20].index
    np.random.seed(42)
    sample_users = np.random.choice(active_users, size=min(10000, len(active_users)), replace=False)
    filtered_ratings = ratings_df[ratings_df["user_id"].isin(sample_users)].copy()

    # Save compact ratings sample
    sample_path = os.path.join(data_dir, "ratings_sample.csv")
    filtered_ratings[["user_id", "book_id", "rating"]].to_csv(sample_path, index=False)
    print(f"Saved {len(filtered_ratings):,} sampled ratings to {sample_path}")

    # 5. Run leak-free evaluation
    print("[5/5] Running leak-free evaluation...")
    evaluator = Evaluator(data_dir=data_dir)
    eval_results = evaluator.run_evaluation()

    elapsed = time.time() - start_time
    print(f"\n=== Training Pipeline Complete in {elapsed:.1f}s ===")
    return eval_results


def main():
    parser = argparse.ArgumentParser(description="Run recommender training pipeline")
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR, help="Path to data directory")
    args = parser.parse_args()
    train_pipeline(data_dir=args.data_dir)


if __name__ == "__main__":
    main()
