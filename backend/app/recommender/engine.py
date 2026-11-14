"""
backend/app/recommender/engine.py
---------------------------------
Backend Recommender Engine connecting the FastAPI routes and SQLite database
directly to the core Python Machine Learning package (ml).
"""

import os
import sys
import json
from typing import List, Dict, Any, Optional
import numpy as np

# Ensure project root is in sys.path so 'ml' is always resolvable
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from ml import RecommenderSystem

try:
    from ..database import get_db
except (ImportError, ValueError):
    from backend.app.database import get_db

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "data"))


class RecommenderEngine:
    """
    Service layer bridging the FastAPI application and SQLite persistence
    with the core 'ml' package recommendation algorithms.
    """

    def __init__(self, data_dir: Optional[str] = None):
        self.data_dir = os.path.abspath(data_dir or DATA_DIR)
        print("Initializing RecommenderEngine with core 'ml' package...")

        # Initialize core ML RecommenderSystem
        self.ml_system = RecommenderSystem(data_dir=self.data_dir)

        # Expose references for route compatibility
        self.books_list = self.ml_system.books_list
        self.books_dict = self.ml_system.books_dict
        self.book_id_to_idx = self.ml_system.book_id_to_idx
        self.idx_to_book_id = self.ml_system.idx_to_book_id
        self.n_books = self.ml_system.n_books
        self.tfidf_matrix = self.ml_system.tfidf_matrix
        self.top_similar_books = self.ml_system.top_similar_books
        self.ratings_df = self.ml_system.ratings_df

        # Load evaluation metrics
        eval_path = os.path.join(self.data_dir, "evaluation_metrics.json")
        if os.path.exists(eval_path):
            with open(eval_path, "r", encoding="utf-8") as f:
                self.evaluation_metrics = json.load(f)
        else:
            self.evaluation_metrics = {}

        # Enrich books with ISBN identifiers and summary previews from books.csv
        try:
            import pandas as pd
            csv_path = os.path.join(self.data_dir, "books.csv")
            if os.path.exists(csv_path):
                df_meta = pd.read_csv(csv_path, usecols=["book_id", "isbn", "isbn13"])
                meta_dict = df_meta.set_index("book_id").to_dict(orient="index")
                for b in self.books_list:
                    bid = b["book_id"]
                    meta = meta_dict.get(bid, {})
                    b["isbn"] = str(meta.get("isbn", "")) if pd.notna(meta.get("isbn")) else ""
                    b["isbn13"] = str(int(meta.get("isbn13"))) if pd.notna(meta.get("isbn13")) else ""
                    if "summary" not in b or not b["summary"]:
                        tags_snippet = ", ".join(b.get("tags", [])[:3])
                        b["summary"] = (
                            f"An acclaimed {b.get('primary_genre', 'Literary')} work by {b.get('authors', 'Unknown')} "
                            f"(published in {b.get('original_publication_year', 'N/A')}). Themes: {tags_snippet}."
                        )
        except Exception as e:
            print(f"Warning enriching books with ISBNs: {e}")

        print("RecommenderEngine loaded successfully with ML package!")

    def get_book(self, book_id: int) -> Optional[Dict[str, Any]]:
        return self.ml_system.get_book(book_id)

    def search_books(
        self,
        query: str = "",
        genre: str = "",
        sort_by: str = "popularity",
        page: int = 1,
        limit: int = 20
    ) -> Dict[str, Any]:
        results = self.books_list

        if query:
            q = query.lower().strip()
            results = [
                b for b in results
                if q in b["title"].lower() or q in b["authors"].lower() or any(q in t.lower() for t in b["tags"])
            ]

        if genre and genre.lower() != "all":
            g = genre.lower().strip()
            results = [
                b for b in results
                if any(g in bg.lower() for bg in b["genres"]) or g in b["primary_genre"].lower()
            ]

        if sort_by == "popularity":
            results = sorted(results, key=lambda x: x["weighted_rating"], reverse=True)
        elif sort_by == "rating":
            results = sorted(results, key=lambda x: x["average_rating"], reverse=True)
        elif sort_by == "votes":
            results = sorted(results, key=lambda x: x["ratings_count"], reverse=True)
        elif sort_by == "year_newest":
            results = sorted(results, key=lambda x: x["original_publication_year"], reverse=True)
        elif sort_by == "year_oldest":
            results = sorted(results, key=lambda x: x["original_publication_year"])
        elif sort_by == "title":
            results = sorted(results, key=lambda x: x["title"])

        total_count = len(results)
        start = (page - 1) * limit
        end = start + limit
        paged_items = results[start:end]

        return {
            "total": total_count,
            "page": page,
            "limit": limit,
            "total_pages": (total_count + limit - 1) // limit,
            "books": paged_items
        }

    def get_user_interactions_and_ratings(self, user_id: str):
        conn = get_db()
        cursor = conn.cursor()

        # Ratings
        cursor.execute("SELECT book_id, rating FROM user_ratings WHERE user_id = ?", (user_id,))
        ratings = {row["book_id"]: float(row["rating"]) for row in cursor.fetchall()}

        # Preferences
        cursor.execute("SELECT favorite_genres, favorite_authors FROM user_preferences WHERE user_id = ?", (user_id,))
        pref_row = cursor.fetchone()
        fav_genres = json.loads(pref_row["favorite_genres"]) if pref_row and pref_row["favorite_genres"] else []
        fav_authors = json.loads(pref_row["favorite_authors"]) if pref_row and pref_row["favorite_authors"] else []

        # Library status
        cursor.execute("SELECT book_id, status FROM user_library WHERE user_id = ?", (user_id,))
        library = {row["book_id"]: row["status"] for row in cursor.fetchall()}

        # Disliked recommendations
        cursor.execute("SELECT book_id FROM disliked_recommendations WHERE user_id = ?", (user_id,))
        disliked_bids = set(row["book_id"] for row in cursor.fetchall())

        # Viewing durations
        cursor.execute("SELECT book_id, duration_seconds FROM viewing_durations WHERE user_id = ?", (user_id,))
        viewing_rows = cursor.fetchall()
        viewing_stats = {row["book_id"]: float(row["duration_seconds"]) for row in viewing_rows}

        # Interactions (like, dislike, view, purchase)
        cursor.execute("SELECT book_id, action, weight FROM user_interactions WHERE user_id = ?", (user_id,))
        interactions = [(row["book_id"], row["action"], float(row["weight"])) for row in cursor.fetchall()]

        # Include saved books in interactions as positive intent (weight = 1.0) if not already present
        interacted_bids = set(item[0] for item in interactions)
        for bid, st in library.items():
            if st == "saved" and bid not in interacted_bids and bid not in disliked_bids:
                interactions.append((bid, "save", 1.0))

        # Include engaged viewing duration (> 15s) as weak positive (weight = 0.4)
        for bid, dur in viewing_stats.items():
            if dur >= 15.0 and bid not in interacted_bids and bid not in disliked_bids:
                interactions.append((bid, "view_engaged", 0.4))

        conn.close()
        return ratings, fav_genres, fav_authors, library, interactions, disliked_bids

    def get_user_profile_summary(self, user_id: str) -> Dict[str, Any]:
        ratings, fav_genres, fav_authors, library, interactions, disliked_bids = self.get_user_interactions_and_ratings(user_id)

        genre_counts = {}
        genre_ratings = {}
        for bid, r in ratings.items():
            book = self.get_book(bid)
            if book:
                for g in book["genres"]:
                    genre_counts[g] = genre_counts.get(g, 0) + 1
                    genre_ratings.setdefault(g, []).append(r)

        genre_stats = []
        for g, count in sorted(genre_counts.items(), key=lambda x: x[1], reverse=True)[:8]:
            avg_r = float(np.mean(genre_ratings[g]))
            genre_stats.append({
                "genre": g,
                "count": count,
                "avg_rating": round(avg_r, 2)
            })

        # Count positive and negative interaction signals
        likes_count = sum(1 for item in interactions if item[1] == "like")
        positive_signals = sum(1 for r in ratings.values() if r >= 4.0) + likes_count + sum(1 for s in library.values() if s == "saved")
        negative_signals = sum(1 for r in ratings.values() if r <= 2.0) + len(disliked_bids)

        return {
            "user_id": user_id,
            "total_ratings": len(ratings),
            "avg_rating": round(float(np.mean(list(ratings.values()))), 2) if ratings else 0.0,
            "total_saved": sum(1 for s in library.values() if s == "saved"),
            "total_read": sum(1 for s in library.values() if s == "read"),
            "total_liked": likes_count,
            "total_disliked": len(disliked_bids),
            "positive_signals_count": positive_signals,
            "negative_signals_count": negative_signals,
            "favorite_genres": fav_genres,
            "favorite_authors": fav_authors,
            "genre_stats": genre_stats,
            "has_history": len(ratings) > 0 or len(fav_genres) > 0 or len(interactions) > 0
        }

    # ================= 1. POPULARITY-BASED =================
    def recommend_popular(
        self,
        user_id: Optional[str] = None,
        genre: Optional[str] = None,
        n: int = 10
    ) -> List[Dict[str, Any]]:
        exclude_bids = set()
        if user_id:
            ratings, _, _, library, _, disliked_bids = self.get_user_interactions_and_ratings(user_id)
            exclude_bids = set(ratings.keys()) | set(library.keys()) | disliked_bids

        return self.ml_system.recommend_popularity(exclude_book_ids=exclude_bids, genre=genre, top_n=n)

    # ================= 2. CONTENT-BASED FILTERING =================
    def recommend_content_based(self, user_id: str, n: int = 10) -> List[Dict[str, Any]]:
        ratings, fav_genres, fav_authors, library, interactions, disliked_bids = self.get_user_interactions_and_ratings(user_id)
        exclude_bids = set(ratings.keys()) | set(library.keys()) | disliked_bids

        return self.ml_system.recommend_content(
            user_ratings=ratings,
            interactions=interactions,
            fav_genres=fav_genres,
            fav_authors=fav_authors,
            exclude_book_ids=exclude_bids,
            disliked_book_ids=disliked_bids,
            top_n=n
        )

    # ================= 3. COLLABORATIVE FILTERING =================
    def recommend_collaborative(self, user_id: str, n: int = 10) -> List[Dict[str, Any]]:
        ratings, fav_genres, fav_authors, library, _, disliked_bids = self.get_user_interactions_and_ratings(user_id)
        exclude_bids = set(ratings.keys()) | set(library.keys()) | disliked_bids

        return self.ml_system.recommend_collaborative(
            user_ratings=ratings,
            exclude_book_ids=exclude_bids,
            top_n=n
        )

    # ================= 4. HYBRID RECOMMENDATION =================
    def recommend_hybrid(self, user_id: str, alpha: float = 0.5, n: int = 10) -> List[Dict[str, Any]]:
        ratings, fav_genres, fav_authors, library, interactions, disliked_bids = self.get_user_interactions_and_ratings(user_id)
        exclude_bids = set(ratings.keys()) | set(library.keys()) | disliked_bids

        return self.ml_system.recommend_hybrid(
            user_ratings=ratings,
            interactions=interactions,
            fav_genres=fav_genres,
            fav_authors=fav_authors,
            exclude_book_ids=exclude_bids,
            disliked_book_ids=disliked_bids,
            alpha=alpha,
            top_n=n
        )

    # ================= 5. BECAUSE YOU LIKED =================
    def recommend_because_you_liked(
        self,
        user_id: str,
        book_id: Optional[int] = None,
        n: int = 6
    ) -> Dict[str, Any]:
        ratings, _, _, library, _, disliked_bids = self.get_user_interactions_and_ratings(user_id)
        exclude_bids = set(ratings.keys()) | set(library.keys()) | disliked_bids

        target_book = None
        if book_id and book_id in self.books_dict:
            target_book = self.books_dict[book_id]
        elif ratings:
            sorted_ratings = sorted(ratings.items(), key=lambda x: x[1], reverse=True)
            for bid, r in sorted_ratings:
                if bid in self.books_dict:
                    target_book = self.books_dict[bid]
                    break

        if not target_book:
            target_book = self.books_dict.get(1, self.books_list[0])

        return self.ml_system.recommend_because_you_liked(
            book_id=target_book["book_id"],
            exclude_book_ids=exclude_bids,
            top_n=n
        )

    # ================= 6. DISCOVER SOMETHING NEW =================
    def recommend_discover_new(self, user_id: str, n: int = 6) -> List[Dict[str, Any]]:
        ratings, fav_genres, _, library, _, disliked_bids = self.get_user_interactions_and_ratings(user_id)
        exclude_bids = set(ratings.keys()) | set(library.keys()) | disliked_bids

        return self.ml_system.recommend_discover_new(
            user_ratings=ratings,
            fav_genres=fav_genres,
            exclude_book_ids=exclude_bids,
            top_n=n
        )

    # ================= 7. LIVE INTERACTION SIMULATION =================
    def simulate_interaction_update(self, user_id: str, new_book_id: int, new_rating: float) -> Dict[str, Any]:
        """
        Demonstrates the dynamic learning capability:
        1. Recommendations BEFORE new rating.
        2. Applies rating to user preference vector.
        3. Recommendations AFTER new rating.
        4. Analyzes shifts in rankings and newly entered titles.
        """
        ratings, fav_genres, fav_authors, library, interactions, disliked_bids = self.get_user_interactions_and_ratings(user_id)
        exclude_bids = set(ratings.keys()) | set(library.keys()) | disliked_bids

        # Before recs
        before_recs = self.ml_system.recommend_hybrid(
            user_ratings=ratings,
            interactions=interactions,
            fav_genres=fav_genres,
            fav_authors=fav_authors,
            exclude_book_ids=exclude_bids,
            disliked_book_ids=disliked_bids,
            alpha=0.5,
            top_n=8
        )

        # Simulated after recs
        sim_ratings = dict(ratings)
        sim_ratings[new_book_id] = new_rating
        sim_exclude = set(exclude_bids) | {new_book_id}

        after_recs = self.ml_system.recommend_hybrid(
            user_ratings=sim_ratings,
            interactions=interactions,
            fav_genres=fav_genres,
            fav_authors=fav_authors,
            exclude_book_ids=sim_exclude,
            disliked_book_ids=disliked_bids,
            alpha=0.5,
            top_n=8
        )

        new_book = self.get_book(new_book_id)
        target_title = new_book["title"] if new_book else f"Book #{new_book_id}"

        before_bids = [b["book_id"] for b in before_recs]
        after_bids = [b["book_id"] for b in after_recs]
        newly_entered = [b for b in after_recs if b["book_id"] not in before_bids]
        dropped_out = [b for b in before_recs if b["book_id"] not in after_bids]

        return {
            "book_rated": new_book,
            "rating_given": new_rating,
            "before_recommendations": before_recs,
            "after_recommendations": after_recs,
            "newly_entered_books": newly_entered,
            "dropped_out_books": dropped_out,
            "profile_shift_summary": (
                f"Your {new_rating}/5 rating for '{target_title}' ({new_book['primary_genre'] if new_book else ''}) "
                f"adjusted your preference vector weights, causing {len(newly_entered)} new title(s) to enter your top recommendations."
            )
        }
