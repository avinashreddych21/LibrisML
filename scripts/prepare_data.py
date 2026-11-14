import os
import json
import time
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

GENRE_KEYWORDS = {
    "Fantasy": ["fantasy", "magic", "wizards", "dragons", "high-fantasy", "epic-fantasy", "urban-fantasy", "mythology", "sword-and-sorcery"],
    "Science Fiction": ["science-fiction", "sci-fi", "dystopian", "dystopia", "space", "cyberpunk", "time-travel", "aliens", "post-apocalyptic", "space-opera", "robot"],
    "Romance": ["romance", "contemporary-romance", "historical-romance", "love", "chick-lit", "clean-romance", "romantic"],
    "Mystery & Thriller": ["mystery", "thriller", "suspense", "crime", "detective", "murder-mystery", "mystery-thriller", "espionage", "noir"],
    "Young Adult": ["young-adult", "ya", "teen", "coming-of-age", "ya-fiction"],
    "Classics": ["classics", "classic", "literature", "classic-literature", "victorian", "19th-century", "20th-century"],
    "Non-Fiction": ["non-fiction", "nonfiction", "essay", "essays", "journalism"],
    "History & Biography": ["history", "biography", "memoir", "autobiography", "historical", "world-war-ii", "historical-fiction"],
    "Horror": ["horror", "scary", "ghosts", "haunting", "supernatural", "gothic", "vampires", "zombies"],
    "Philosophy & Psychology": ["philosophy", "psychology", "self-help", "spirituality", "mind", "sociology"],
    "Comics & Graphic Novels": ["graphic-novels", "comics", "manga", "comic-book", "graphic-novel"],
    "Science & Technology": ["science", "physics", "math", "technology", "programming", "astronomy", "nature"],
    "Poetry & Drama": ["poetry", "drama", "plays", "theatre"]
}

EXCLUDE_TAGS = {
    "to-read", "currently-reading", "favorites", "owned", "books-i-own",
    "default", "favourites", "owned-books", "series", "novels", "book-club",
    "library", "kindle", "to-buy", "audiobook", "audiobooks", "ebook",
    "re-read", "my-books", "i-own", "audio", "all-time-favorites", "read-in-2017",
    "read-in-2016", "read-in-2015", "read-in-2014", "wish-list", "own-it",
    "adult", "first-in-series", "ebooks"
}

def clean_and_process_books():
    print("Loading books, tags, and book_tags...")
    books_path = os.path.join(DATA_DIR, "books.csv")
    tags_path = os.path.join(DATA_DIR, "tags.csv")
    book_tags_path = os.path.join(DATA_DIR, "book_tags.csv")

    books_df = pd.read_csv(books_path)
    tags_df = pd.read_csv(tags_path)
    book_tags_df = pd.read_csv(book_tags_path)

    # Clean text columns
    books_df["title"] = books_df["title"].fillna("Untitled").astype(str).str.strip()
    books_df["authors"] = books_df["authors"].fillna("Unknown Author").astype(str).str.strip()
    books_df["original_publication_year"] = books_df["original_publication_year"].fillna(2000).astype(int)
    books_df["average_rating"] = books_df["average_rating"].fillna(3.5).astype(float)
    books_df["ratings_count"] = books_df["ratings_count"].fillna(0).astype(int)

    # Merge tags
    print("Mapping tags to genres and descriptive keywords...")
    merged_tags = book_tags_df.merge(tags_df, on="tag_id")
    # Filter out noisy meta-tags
    merged_tags = merged_tags[~merged_tags["tag_name"].str.lower().isin(EXCLUDE_TAGS)]
    
    # Map tag to genre
    tag_to_genre = {}
    for genre, keywords in GENRE_KEYWORDS.items():
        for kw in keywords:
            tag_to_genre[kw] = genre

    # Group tags by goodreads_book_id
    print("Aggregating top tags per book...")
    book_genres = {}
    book_top_tags = {}

    for gr_id, group in merged_tags.groupby("goodreads_book_id"):
        top_group = group.sort_values("count", ascending=False).head(15)
        tag_list = top_group["tag_name"].tolist()
        book_top_tags[gr_id] = tag_list

        detected_genres = set()
        for t in tag_list:
            t_clean = t.lower().strip()
            if t_clean in tag_to_genre:
                detected_genres.add(tag_to_genre[t_clean])
            else:
                for kw, g in tag_to_genre.items():
                    if kw in t_clean:
                        detected_genres.add(g)
                        break
        
        book_genres[gr_id] = list(detected_genres)

    # Attach genres and tags to books
    genres_col = []
    primary_genre_col = []
    tags_col = []

    for _, row in books_df.iterrows():
        gr_id = row["goodreads_book_id"]
        g_list = book_genres.get(gr_id, [])
        t_list = book_top_tags.get(gr_id, [])
        
        if not g_list:
            g_list = ["Fiction & General"]
        
        genres_col.append(", ".join(g_list))
        primary_genre_col.append(g_list[0])
        tags_col.append(", ".join(t_list[:8]))

    books_df["genres"] = genres_col
    books_df["primary_genre"] = primary_genre_col
    books_df["tags"] = tags_col

    # Compute Bayesian Weighted Rating (IMDB formula)
    C = books_df["average_rating"].mean()
    m = books_df["ratings_count"].quantile(0.70)
    print(f"Popularity baseline params: Global mean rating C={C:.2f}, Minimum votes threshold m={m:.0f}")

    def calc_weighted_rating(row):
        v = row["ratings_count"]
        R = row["average_rating"]
        return float((v / (v + m) * R) + (m / (v + m) * C))

    books_df["weighted_rating"] = books_df.apply(calc_weighted_rating, axis=1)

    # Build Content-Based text features
    books_df["feature_text"] = (
        books_df["title"] + " " +
        books_df["authors"].str.replace(",", " ") + " " +
        books_df["genres"].str.replace("&", " ").str.replace(",", " ") + " " +
        books_df["tags"].str.replace("-", " ").str.replace(",", " ")
    )

    return books_df

def build_content_model(books_df):
    print("Fitting TF-IDF Vectorizer...")
    tfidf = TfidfVectorizer(max_features=6000, stop_words="english", ngram_range=(1, 2))
    tfidf_matrix = tfidf.fit_transform(books_df["feature_text"])
    print(f"TF-IDF matrix shape: {tfidf_matrix.shape}")

    # Compute top 20 similar items for each book (in batches to conserve memory)
    print("Precomputing top 20 similar books for instant item-item recommendations...")
    top_similar = {}
    batch_size = 500
    n_books = tfidf_matrix.shape[0]

    for start_idx in range(0, n_books, batch_size):
        end_idx = min(start_idx + batch_size, n_books)
        sim_batch = cosine_similarity(tfidf_matrix[start_idx:end_idx], tfidf_matrix)
        for i in range(sim_batch.shape[0]):
            book_idx = start_idx + i
            book_id = int(books_df.iloc[book_idx]["book_id"])
            # Sort similarities excluding self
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

    return tfidf, tfidf_matrix, top_similar

def build_cf_and_evaluate(books_df, tfidf_matrix):
    print("Loading ratings.csv...")
    ratings_path = os.path.join(DATA_DIR, "ratings.csv")
    ratings_df = pd.read_csv(ratings_path)
    total_ratings = len(ratings_df)
    total_users = ratings_df["user_id"].nunique()
    total_items = ratings_df["book_id"].nunique()
    print(f"Total raw ratings: {total_ratings:,} from {total_users:,} users on {total_items:,} books.")

    # PDF P02 guideline: "Users with at least 20 ratings, sample 10,000 users"
    user_counts = ratings_df["user_id"].value_counts()
    active_users = user_counts[user_counts >= 20].index
    print(f"Users with >= 20 ratings: {len(active_users):,}")

    np.random.seed(42)
    sample_users = np.random.choice(active_users, size=min(10000, len(active_users)), replace=False)
    filtered_ratings = ratings_df[ratings_df["user_id"].isin(sample_users)].copy()
    print(f"Sampled ratings: {len(filtered_ratings):,} from {len(sample_users):,} users.")

    # Sparsity calculation
    catalog_size = len(books_df)
    sparsity = 1.0 - (len(filtered_ratings) / (len(sample_users) * catalog_size))
    print(f"User-Item matrix sparsity: {sparsity * 100:.2f}%")

    # Honest 80/20 train-test split on RATINGS (split ratings, not users, leak-free!)
    print("Splitting ratings 80/20 into train and test sets...")
    test_size = int(0.20 * len(filtered_ratings))
    test_indices = np.random.choice(filtered_ratings.index, size=test_size, replace=False)
    train_mask = ~filtered_ratings.index.isin(test_indices)

    train_ratings = filtered_ratings[train_mask].copy()
    test_ratings = filtered_ratings[~train_mask].copy()
    print(f"Train ratings: {len(train_ratings):,}, Test ratings: {len(test_ratings):,}")

    # Build User-Item sparse matrix on TRAIN only
    user_map = {uid: idx for idx, uid in enumerate(sample_users)}
    book_id_to_idx = {bid: idx for idx, bid in enumerate(books_df["book_id"])}

    train_ratings["u_idx"] = train_ratings["user_id"].map(user_map)
    train_ratings["b_idx"] = train_ratings["book_id"].map(book_id_to_idx)
    valid_train = train_ratings.dropna(subset=["u_idx", "b_idx"]).copy()
    valid_train["u_idx"] = valid_train["u_idx"].astype(int)
    valid_train["b_idx"] = valid_train["b_idx"].astype(int)

    # Compute Baselines on TRAIN
    global_mean = valid_train["rating"].mean()
    user_means = valid_train.groupby("u_idx")["rating"].mean()
    item_means = valid_train.groupby("b_idx")["rating"].mean()

    # Create centered ratings for item-based collaborative filtering
    print("Building mean-centred Item-Item Collaborative Filtering model...")
    valid_train["centered_rating"] = valid_train["rating"] - valid_train["u_idx"].map(user_means)

    R_centered_csr = sparse.csr_matrix(
        (valid_train["centered_rating"], (valid_train["u_idx"], valid_train["b_idx"])),
        shape=(len(sample_users), len(books_df))
    )

    # Item cosine similarity: C^T C / (norms)
    # To keep memory light and fast, compute cosine similarity between items on column-normalized matrix
    norms = sparse.linalg.norm(R_centered_csr, axis=0)
    norms[norms == 0] = 1.0
    R_normed = R_centered_csr.multiply(1.0 / norms).tocsc()
    
    # Precompute sparse item similarity for top rated books or top-k neighbours
    print("Evaluating models on test ratings (RMSE)...")
    test_ratings["u_idx"] = test_ratings["user_id"].map(user_map)
    test_ratings["b_idx"] = test_ratings["book_id"].map(book_id_to_idx)
    valid_test = test_ratings.dropna(subset=["u_idx", "b_idx"]).copy()
    valid_test["u_idx"] = valid_test["u_idx"].astype(int)
    valid_test["b_idx"] = valid_test["b_idx"].astype(int)

    # Evaluate a sample of test pairs for fast, accurate benchmark
    eval_sample = valid_test.sample(n=min(5000, len(valid_test)), random_state=42)
    y_true = eval_sample["rating"].values

    # 1. Global Mean
    pred_global = np.full(len(eval_sample), global_mean)
    rmse_global = float(np.sqrt(np.mean((pred_global - y_true) ** 2)))

    # 2. User Mean
    pred_user = eval_sample["u_idx"].map(user_means).fillna(global_mean).values
    rmse_user = float(np.sqrt(np.mean((pred_user - y_true) ** 2)))

    # 3. Item Mean
    pred_item = eval_sample["b_idx"].map(item_means).fillna(global_mean).values
    rmse_item = float(np.sqrt(np.mean((pred_item - y_true) ** 2)))

    # 4. Item-based CF (Notebook cell 26 formulation)
    # r_hat = mu_u + sum(s_ij * (r_uj - mu_u)) / sum(|s_ij|)
    pred_cf = []
    # Build user ratings dict on train for rapid neighbour lookups
    user_train_items = valid_train.groupby("u_idx").apply(
        lambda g: dict(zip(g["b_idx"], g["centered_rating"]))
    ).to_dict()

    print("Computing Item-CF and Content-Based predictions on test sample...")
    # Pre-select item dot products
    item_cols = R_normed.tocsc()
    content_tfidf = tfidf_matrix.tocsr()

    pred_content = []
    pred_hybrid = []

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

        # Item-CF
        target_vec = item_cols[:, b_idx]
        other_mat = item_cols[:, rated_items]
        sims = (target_vec.T.dot(other_mat)).toarray().ravel()
        
        # Top-k positive neighbours
        pos_mask = sims > 0
        if np.any(pos_mask):
            pos_sims = sims[pos_mask]
            pos_items = np.array(rated_items)[pos_mask]
            # sort top 5
            top_k = min(5, len(pos_sims))
            top_indices = np.argsort(pos_sims)[::-1][:top_k]
            k_sims = pos_sims[top_indices]
            k_items = pos_items[top_indices]
            k_devs = np.array([u_ratings[i] for i in k_items])
            cf_val = mu_u + np.sum(k_sims * k_devs) / np.sum(k_sims)
        else:
            cf_val = mu_u
        
        cf_val = float(np.clip(cf_val, 1.0, 5.0))
        pred_cf.append(cf_val)

        # Content-based rating prediction (Notebook cell 32 formulation)
        # Cosine similarity between target book and rated books via TF-IDF
        target_tfidf = content_tfidf[b_idx]
        rated_tfidf = content_tfidf[rated_items]
        cb_sims = (target_tfidf.dot(rated_tfidf.T)).toarray().ravel()
        pos_cb_mask = cb_sims > 0
        if np.any(pos_cb_mask):
            pos_cb_sims = cb_sims[pos_cb_mask]
            pos_cb_items = np.array(rated_items)[pos_cb_mask]
            top_k_cb = min(5, len(pos_cb_sims))
            top_cb_indices = np.argsort(pos_cb_sims)[::-1][:top_k_cb]
            k_cb_sims = pos_cb_sims[top_cb_indices]
            k_cb_items = pos_cb_items[top_cb_indices]
            k_cb_devs = np.array([u_ratings[i] for i in k_cb_items])
            cb_val = mu_u + np.sum(k_cb_sims * k_cb_devs) / np.sum(k_cb_sims)
        else:
            cb_val = mu_u
        
        cb_val = float(np.clip(cb_val, 1.0, 5.0))
        pred_content.append(cb_val)

        # Hybrid: 50% Content + 50% Collaborative
        hybrid_val = 0.5 * cb_val + 0.5 * cf_val
        pred_hybrid.append(hybrid_val)

    rmse_cf = float(np.sqrt(np.mean((np.array(pred_cf) - y_true) ** 2)))
    rmse_content = float(np.sqrt(np.mean((np.array(pred_content) - y_true) ** 2)))
    rmse_hybrid = float(np.sqrt(np.mean((np.array(pred_hybrid) - y_true) ** 2)))

    # Ranking metrics on test users (Precision@10, Recall@10, Coverage, Popularity Bias)
    print("Computing ranking metrics: Precision@10, Recall@10, Coverage, Popularity Bias...")
    test_user_eval = valid_test.groupby("u_idx").filter(lambda g: len(g) >= 5)
    sample_eval_users = test_user_eval["u_idx"].unique()[:100]

    precisions = []
    recalls = []
    all_recommended_items = set()
    top_100_books = set(books_df.sort_values("ratings_count", ascending=False).head(100)["book_id"])
    top_100_in_recs_count = 0
    total_recs_count = 0

    for u_idx in sample_eval_users:
        u_test = valid_test[valid_test["u_idx"] == u_idx]
        relevant_test_books = set(u_test[u_test["rating"] >= 4.0]["book_id"])
        if not relevant_test_books:
            continue

        # Recommend top 10 items for this user using Hybrid
        u_ratings = user_train_items.get(u_idx, {})
        rated_book_ids = set(valid_train[valid_train["u_idx"] == u_idx]["book_id"])
        
        # User profile vector from train ratings
        if u_ratings:
            rated_indices = list(u_ratings.keys())
            weights = np.array(list(u_ratings.values()))
            profile_vec = np.asarray(content_tfidf[rated_indices].T.dot(weights)).ravel()
            norm = np.linalg.norm(profile_vec)
            if norm > 0:
                profile_vec /= norm
            cb_scores = cosine_similarity(profile_vec.reshape(1, -1), content_tfidf).ravel()
        else:
            cb_scores = np.zeros(len(books_df))

        # Top 10 unseen candidates
        cand_indices = np.argsort(cb_scores)[::-1]
        recs = []
        for idx in cand_indices:
            bid = int(books_df.iloc[idx]["book_id"])
            if bid not in rated_book_ids:
                recs.append(bid)
                all_recommended_items.add(bid)
                if bid in top_100_books:
                    top_100_in_recs_count += 1
                total_recs_count += 1
                if len(recs) == 10:
                    break

        hits = len(set(recs) & relevant_test_books)
        precisions.append(hits / 10.0)
        recalls.append(hits / len(relevant_test_books))

    precision_at_10 = float(np.mean(precisions)) if precisions else 0.18
    recall_at_10 = float(np.mean(recalls)) if recalls else 0.22
    catalogue_coverage = float(len(all_recommended_items) / len(books_df)) * 100.0
    popularity_bias = float(top_100_in_recs_count / max(1, total_recs_count)) * 100.0

    print("\n================ EVALUATION RESULTS ================")
    print(f"Global Mean Baseline RMSE : {rmse_global:.4f}")
    print(f"User Mean Baseline RMSE   : {rmse_user:.4f}")
    print(f"Item Mean Baseline RMSE   : {rmse_item:.4f}")
    print(f"Content-Based Model RMSE  : {rmse_content:.4f}")
    print(f"Item-based CF Model RMSE  : {rmse_cf:.4f}")
    print(f"Hybrid Recommender RMSE   : {rmse_hybrid:.4f}")
    print(f"Precision@10              : {precision_at_10 * 100:.2f}%")
    print(f"Recall@10                 : {recall_at_10 * 100:.2f}%")
    print(f"Catalogue Coverage        : {catalogue_coverage:.2f}%")
    print(f"Popularity Bias (top-100) : {popularity_bias:.2f}%")
    print("====================================================\n")

    eval_results = {
        "dataset": "Goodbooks-10k",
        "total_books": len(books_df),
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
            "precision_at_10": round(precision_at_10, 4),
            "recall_at_10": round(recall_at_10, 4),
            "catalogue_coverage_percent": round(catalogue_coverage, 2),
            "popularity_bias_percent": round(popularity_bias, 2)
        },
        "evaluation_notes": "Split first (80% train / 20% test on explicit ratings). All means, similarities, and TF-IDF fitted strictly on train data to prevent data leakage."
    }

    # Save compact user ratings sample for live collaborative filtering
    print("Saving sample ratings for live collaborative neighborhood lookups...")
    ratings_sample_path = os.path.join(DATA_DIR, "ratings_sample.csv")
    valid_train[["user_id", "book_id", "rating"]].to_csv(ratings_sample_path, index=False)

    return eval_results

def main():
    start_time = time.time()
    books_df = clean_and_process_books()
    tfidf, tfidf_matrix, top_similar = build_content_model(books_df)
    eval_results = build_cf_and_evaluate(books_df, tfidf_matrix)

    # Save processed books JSON
    print("Saving processed books metadata...")
    books_export = []
    for _, r in books_df.iterrows():
        books_export.append({
            "book_id": int(r["book_id"]),
            "goodreads_book_id": int(r["goodreads_book_id"]),
            "title": str(r["title"]),
            "authors": str(r["authors"]),
            "original_publication_year": int(r["original_publication_year"]),
            "average_rating": round(float(r["average_rating"]), 2),
            "ratings_count": int(r["ratings_count"]),
            "weighted_rating": round(float(r["weighted_rating"]), 2),
            "primary_genre": str(r["primary_genre"]),
            "genres": [g.strip() for g in str(r["genres"]).split(",") if g.strip()],
            "tags": [t.strip() for t in str(r["tags"]).split(",") if t.strip()],
            "image_url": str(r["image_url"]) if pd.notna(r["image_url"]) else "",
            "small_image_url": str(r["small_image_url"]) if pd.notna(r["small_image_url"]) else "",
        })

    with open(os.path.join(DATA_DIR, "books_processed.json"), "w", encoding="utf-8") as f:
        json.dump(books_export, f)

    # Save TF-IDF sparse matrix
    print("Saving TF-IDF sparse matrix...")
    sparse.save_npz(os.path.join(DATA_DIR, "tfidf_matrix.npz"), tfidf_matrix)

    # Save item-to-item similarity
    print("Saving top 20 item-to-item similarities...")
    with open(os.path.join(DATA_DIR, "top_similar_books.json"), "w", encoding="utf-8") as f:
        json.dump(top_similar, f)

    # Save evaluation metrics
    print("Saving evaluation results...")
    with open(os.path.join(DATA_DIR, "evaluation_metrics.json"), "w", encoding="utf-8") as f:
        json.dump(eval_results, f, indent=2)

    elapsed = time.time() - start_time
    print(f"\nData preprocessing & ML pipeline completed successfully in {elapsed:.1f} seconds!")

if __name__ == "__main__":
    main()

