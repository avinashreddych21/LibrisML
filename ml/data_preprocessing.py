"""
ml/data_preprocessing.py
------------------------
Data ingestion, cleaning, feature engineering, and sparse matrix representations
for the Goodbooks-10k recommendation pipeline.
"""

import os
import json
from typing import Dict, List, Tuple, Any
import numpy as np
import pandas as pd
from scipy import sparse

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


class DataLoader:
    """Loads raw or processed dataset files with validation."""

    def __init__(self, data_dir: str):
        self.data_dir = os.path.abspath(data_dir)

    def load_books_raw(self) -> pd.DataFrame:
        path = os.path.join(self.data_dir, "books.csv")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing books file at {path}")
        return pd.read_csv(path)

    def load_ratings_raw(self) -> pd.DataFrame:
        path = os.path.join(self.data_dir, "ratings.csv")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing ratings file at {path}")
        return pd.read_csv(path)

    def load_ratings_sample(self) -> pd.DataFrame:
        path = os.path.join(self.data_dir, "ratings_sample.csv")
        if os.path.exists(path):
            return pd.read_csv(path)
        return self.load_ratings_raw()

    def load_tags_raw(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        tags_path = os.path.join(self.data_dir, "tags.csv")
        book_tags_path = os.path.join(self.data_dir, "book_tags.csv")
        if not os.path.exists(tags_path) or not os.path.exists(book_tags_path):
            raise FileNotFoundError("Missing tags.csv or book_tags.csv")
        return pd.read_csv(tags_path), pd.read_csv(book_tags_path)

    def load_processed_books(self) -> List[Dict[str, Any]]:
        path = os.path.join(self.data_dir, "books_processed.json")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing books_processed.json at {path}")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_tfidf_matrix(self) -> sparse.csr_matrix:
        path = os.path.join(self.data_dir, "tfidf_matrix.npz")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing tfidf_matrix.npz at {path}")
        return sparse.load_npz(path).tocsr()

    def load_top_similar_books(self) -> Dict[str, List[Dict[str, Any]]]:
        path = os.path.join(self.data_dir, "top_similar_books.json")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing top_similar_books.json at {path}")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)


class Preprocessor:
    """Preprocesses raw Goodbooks-10k datasets into feature matrices and mappings."""

    def __init__(self, data_dir: str):
        self.data_dir = os.path.abspath(data_dir)
        self.loader = DataLoader(data_dir)

    def process_books_metadata(self, books_df: pd.DataFrame, tags_df: pd.DataFrame, book_tags_df: pd.DataFrame) -> pd.DataFrame:
        """Cleans text fields, tags, genres, and calculates Bayesian Weighted Rating."""
        df = books_df.copy()

        # Handle missing values
        df["title"] = df["title"].fillna("Untitled").astype(str).str.strip()
        df["authors"] = df["authors"].fillna("Unknown Author").astype(str).str.strip()
        df["original_publication_year"] = df["original_publication_year"].fillna(2000).astype(int)
        df["average_rating"] = df["average_rating"].fillna(3.5).astype(float)
        df["ratings_count"] = df["ratings_count"].fillna(0).astype(int)

        # Merge tags & filter noisy meta-tags
        merged_tags = book_tags_df.merge(tags_df, on="tag_id")
        merged_tags = merged_tags[~merged_tags["tag_name"].str.lower().isin(EXCLUDE_TAGS)]

        tag_to_genre = {}
        for genre, keywords in GENRE_KEYWORDS.items():
            for kw in keywords:
                tag_to_genre[kw] = genre

        # Aggregate top tags per goodreads_book_id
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

        genres_col = []
        primary_genre_col = []
        tags_col = []

        for _, row in df.iterrows():
            gr_id = row["goodreads_book_id"]
            g_list = book_genres.get(gr_id, [])
            t_list = book_top_tags.get(gr_id, [])

            if not g_list:
                g_list = ["Fiction & General"]

            genres_col.append(g_list)
            primary_genre_col.append(g_list[0])
            tags_col.append(t_list[:8])

        df["genres"] = genres_col
        df["primary_genre"] = primary_genre_col
        df["tags"] = tags_col

        # Bayesian Weighted Rating (IMDB formulation)
        # WR = (v / (v + m)) * R + (m / (v + m)) * C
        C = float(df["average_rating"].mean())
        m = float(df["ratings_count"].quantile(0.70))

        def calc_wr(row):
            v = row["ratings_count"]
            R = row["average_rating"]
            if v + m == 0:
                return round(C, 2)
            return round(float((v / (v + m) * R) + (m / (v + m) * C)), 2)

        df["weighted_rating"] = df.apply(calc_wr, axis=1)

        # Content feature representation
        df["feature_text"] = (
            df["title"] + " " +
            df["authors"].str.replace(",", " ") + " " +
            df["genres"].apply(lambda glist: " ".join(glist).replace("&", " ")) + " " +
            df["tags"].apply(lambda tlist: " ".join(tlist).replace("-", " "))
        )

        return df

    @staticmethod
    def build_book_id_mappings(books: List[Dict[str, Any]]) -> Tuple[Dict[int, int], Dict[int, int]]:
        """
        Creates explicit bidirectional mapping between dataset book_id and matrix row index:
        book_id_to_idx: book_id -> matrix row index (0 to N-1)
        idx_to_book_id: matrix row index -> book_id
        """
        book_id_to_idx = {b["book_id"]: idx for idx, b in enumerate(books)}
        idx_to_book_id = {idx: b["book_id"] for idx, b in enumerate(books)}
        return book_id_to_idx, idx_to_book_id

    @staticmethod
    def build_user_id_mappings(unique_user_ids: List[Any]) -> Tuple[Dict[Any, int], Dict[int, Any]]:
        """Creates bidirectional mapping between user_id and matrix index."""
        user_to_idx = {uid: idx for idx, uid in enumerate(unique_user_ids)}
        idx_to_user = {idx: uid for idx, uid in enumerate(unique_user_ids)}
        return user_to_idx, idx_to_user

    @staticmethod
    def build_centered_sparse_matrix(
        ratings_df: pd.DataFrame,
        user_to_idx: Dict[Any, int],
        book_id_to_idx: Dict[int, int],
        n_users: int,
        n_books: int
    ) -> Tuple[sparse.csr_matrix, sparse.csc_matrix, Dict[Any, float], float]:
        """
        Builds a sparse mean-centered user-item matrix where missing ratings are 0 (representing neutral/no-opinion),
        and column-normalizes it for item-item cosine similarity.
        """
        df = ratings_df.copy()
        df["u_idx"] = df["user_id"].map(user_to_idx)
        df["b_idx"] = df["book_id"].map(book_id_to_idx)

        valid = df.dropna(subset=["u_idx", "b_idx"]).copy()
        valid["u_idx"] = valid["u_idx"].astype(int)
        valid["b_idx"] = valid["b_idx"].astype(int)

        # Compute per-user means on explicit ratings
        user_means = valid.groupby("user_id")["rating"].mean().to_dict()
        global_mean = float(valid["rating"].mean())

        # Mean-centering: (r_ui - mu_u)
        valid["centered"] = valid["rating"] - valid["user_id"].map(user_means)

        # Sparse Users x Items matrix
        R_centered = sparse.csr_matrix(
            (valid["centered"], (valid["u_idx"], valid["b_idx"])),
            shape=(n_users, n_books),
            dtype=np.float32
        )

        # Column-normalize for cosine similarity between item vectors
        col_norms = sparse.linalg.norm(R_centered, axis=0)
        col_norms[col_norms == 0] = 1.0
        R_normed_csc = R_centered.multiply(1.0 / col_norms).tocsc()

        return R_centered, R_normed_csc, user_means, global_mean
