from fastapi import APIRouter, Query
from pydantic import BaseModel, Field
from typing import Optional
import datetime

try:
    from ..database import get_db
    from ..recommender.engine import RecommenderEngine
except (ImportError, ValueError):
    from backend.app.database import get_db
    from backend.app.recommender.engine import RecommenderEngine

try:
    from ml.interactions import (
        ACTION_STRENGTHS,
        VIEW_DURATION_THRESHOLDS,
        get_viewing_action_and_weight,
        get_rating_weight
    )
except ImportError:
    ACTION_STRENGTHS = {"like": 1.2, "save": 1.0, "dislike": -1.5, "view_engaged": 0.4, "view_brief": 0.05, "purchase": 2.0}
    VIEW_DURATION_THRESHOLDS = {"min_valid": 1.0, "brief": 5.0, "engaged": 15.0, "max_capped": 300.0}
    def get_viewing_action_and_weight(d): return ("view_engaged", 0.4) if d >= 15 else ("view_brief", 0.05)
    def get_rating_weight(r, m=3.5): return r - m

router = APIRouter(prefix="/api/users/{user_id}", tags=["interactions"])

_engine = None

def get_engine():
    global _engine
    if _engine is None:
        _engine = RecommenderEngine()
    return _engine

class RatingInput(BaseModel):
    book_id: int
    rating: float = Field(..., ge=1.0, le=5.0)

class LibraryInput(BaseModel):
    book_id: int
    status: str = Field(..., description="'saved', 'reading', 'read', or 'remove'")

class InteractionInput(BaseModel):
    book_id: int
    action: str = Field(..., description="'like', 'dislike', 'view', 'purchase'")
    weight: Optional[float] = None

class HistoryInput(BaseModel):
    book_id: int
    notes: Optional[str] = ""

class ViewDurationInput(BaseModel):
    book_id: int
    duration_seconds: float = Field(..., ge=0.1, le=1800.0)

class BookActionInput(BaseModel):
    book_id: int

# ================= 1. RATINGS =================
@router.post("/ratings")
def submit_rating(user_id: str, data: RatingInput):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO user_ratings (user_id, book_id, rating, created_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP) "
        "ON CONFLICT(user_id, book_id) DO UPDATE SET rating=excluded.rating, created_at=CURRENT_TIMESTAMP",
        (user_id, data.book_id, data.rating)
    )
    conn.commit()
    conn.close()
    return {"message": f"Rating {data.rating}★ for book {data.book_id} saved successfully"}

@router.delete("/ratings/{book_id}")
def delete_rating(user_id: str, book_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM user_ratings WHERE user_id = ? AND book_id = ?", (user_id, book_id))
    conn.commit()
    conn.close()
    return {"message": "Rating removed"}

# ================= 2. LIKES & DISLIKES (Section 5.B & 5.C) =================
@router.post("/toggle-like")
def toggle_like(user_id: str, data: BookActionInput):
    """Toggles like state without duplicate row accumulation."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id FROM user_interactions WHERE user_id = ? AND book_id = ? AND action = 'like'",
        (user_id, data.book_id)
    )
    existing = cursor.fetchone()

    if existing:
        cursor.execute("DELETE FROM user_interactions WHERE id = ?", (existing["id"],))
        liked = False
        message = "Book unliked"
    else:
        # Also clear any dislike for this book
        cursor.execute("DELETE FROM disliked_recommendations WHERE user_id = ? AND book_id = ?", (user_id, data.book_id))
        cursor.execute("DELETE FROM user_interactions WHERE user_id = ? AND book_id = ? AND action = 'dislike'", (user_id, data.book_id))
        cursor.execute(
            "INSERT INTO user_interactions (user_id, book_id, action, weight, created_at) VALUES (?, ?, 'like', ?, CURRENT_TIMESTAMP)",
            (user_id, data.book_id, ACTION_STRENGTHS["like"])
        )
        liked = True
        message = "Book liked and recorded as positive affinity signal"

    conn.commit()
    conn.close()
    return {"liked": liked, "message": message, "book_id": data.book_id}

@router.post("/dislike")
def dislike_recommendation(user_id: str, data: BookActionInput):
    """
    Records negative recommendation feedback (Section 5.C):
    - Excludes book from future recommendations.
    - Applies negative similarity penalty to near clones.
    - Clears positive 'like' on this book.
    """
    conn = get_db()
    cursor = conn.cursor()

    # 1. Store in disliked_recommendations
    cursor.execute(
        "INSERT INTO disliked_recommendations (user_id, book_id, created_at) VALUES (?, ?, CURRENT_TIMESTAMP) "
        "ON CONFLICT(user_id, book_id) DO UPDATE SET created_at=CURRENT_TIMESTAMP",
        (user_id, data.book_id)
    )

    # 2. Clear any 'like'
    cursor.execute(
        "DELETE FROM user_interactions WHERE user_id = ? AND book_id = ? AND action = 'like'",
        (user_id, data.book_id)
    )

    # 3. Log negative interaction signal
    cursor.execute(
        "DELETE FROM user_interactions WHERE user_id = ? AND book_id = ? AND action = 'dislike'",
        (user_id, data.book_id)
    )
    cursor.execute(
        "INSERT INTO user_interactions (user_id, book_id, action, weight, created_at) VALUES (?, ?, 'dislike', ?, CURRENT_TIMESTAMP)",
        (user_id, data.book_id, ACTION_STRENGTHS["dislike"])
    )

    conn.commit()
    conn.close()
    return {
        "disliked": True,
        "book_id": data.book_id,
        "message": "Recommendation disliked. This book and close duplicates are deprioritized."
    }

@router.delete("/dislike/{book_id}")
def undo_dislike(user_id: str, book_id: int):
    """Undoes negative recommendation feedback."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM disliked_recommendations WHERE user_id = ? AND book_id = ?", (user_id, book_id))
    cursor.execute("DELETE FROM user_interactions WHERE user_id = ? AND book_id = ? AND action = 'dislike'", (user_id, book_id))
    conn.commit()
    conn.close()
    return {"disliked": False, "book_id": book_id, "message": "Dislike removed"}

# ================= 3. ACTIVE VIEWING DURATION (Section 5.F) =================
@router.post("/interactions/view-duration")
def record_viewing_duration(user_id: str, data: ViewDurationInput):
    """
    Persists active viewing duration on book details page (ignoring background tab time).
    Sub-second noise is ignored; duration is capped at 300 seconds.
    """
    sec = float(data.duration_seconds)
    if sec < VIEW_DURATION_THRESHOLDS["min_valid"]:
        return {"recorded": False, "reason": "Duration too brief (< 1.0s) to indicate interest."}

    capped_sec = min(sec, VIEW_DURATION_THRESHOLDS["max_capped"])
    action_type, weight = get_viewing_action_and_weight(capped_sec)

    conn = get_db()
    cursor = conn.cursor()

    # 1. Record viewing session duration
    cursor.execute(
        "INSERT INTO viewing_durations (user_id, book_id, duration_seconds, created_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP)",
        (user_id, data.book_id, round(capped_sec, 2))
    )

    # 2. Record weak behavioural interaction signal
    cursor.execute(
        "INSERT INTO user_interactions (user_id, book_id, action, weight, created_at) VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)",
        (user_id, data.book_id, action_type, weight)
    )

    conn.commit()
    conn.close()

    return {
        "recorded": True,
        "book_id": data.book_id,
        "duration_seconds": round(capped_sec, 2),
        "action": action_type,
        "weight": weight
    }

# ================= 4. RECENT ACTIVITY STREAM (Section 8.C) =================
@router.get("/activity")
def get_recent_activity(user_id: str, limit: int = Query(15, ge=1, le=50)):
    """
    Retrieves chronological user activity stream from real SQLite events:
    - Ratings, saves, reading status changes, viewing sessions, likes, dislikes.
    """
    conn = get_db()
    cursor = conn.cursor()
    engine = get_engine()

    events = []

    # 1. Ratings
    cursor.execute(
        "SELECT book_id, rating, created_at FROM user_ratings WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
        (user_id, limit)
    )
    for row in cursor.fetchall():
        events.append({
            "type": "rating",
            "book_id": row["book_id"],
            "rating": float(row["rating"]),
            "details": f"Rated {row['rating']}★",
            "timestamp": row["created_at"]
        })

    # 2. Library
    cursor.execute(
        "SELECT book_id, status, updated_at FROM user_library WHERE user_id = ? ORDER BY updated_at DESC LIMIT ?",
        (user_id, limit)
    )
    for row in cursor.fetchall():
        st_map = {"saved": "Saved to Want to Read", "reading": "Marked as Reading", "read": "Marked as Finished"}
        events.append({
            "type": "library",
            "book_id": row["book_id"],
            "status": row["status"],
            "details": st_map.get(row["status"], f"Status: {row['status']}"),
            "timestamp": row["updated_at"]
        })

    # 3. Viewing sessions
    cursor.execute(
        "SELECT book_id, duration_seconds, created_at FROM viewing_durations WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
        (user_id, limit)
    )
    for row in cursor.fetchall():
        events.append({
            "type": "view",
            "book_id": row["book_id"],
            "duration": float(row["duration_seconds"]),
            "details": f"Active reading session ({int(row['duration_seconds'])}s)",
            "timestamp": row["created_at"]
        })

    # 4. Likes
    cursor.execute(
        "SELECT book_id, created_at FROM user_interactions WHERE user_id = ? AND action = 'like' ORDER BY created_at DESC LIMIT ?",
        (user_id, limit)
    )
    for row in cursor.fetchall():
        events.append({
            "type": "like",
            "book_id": row["book_id"],
            "details": "Liked title",
            "timestamp": row["created_at"]
        })

    # 5. Dislikes
    cursor.execute(
        "SELECT book_id, created_at FROM disliked_recommendations WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
        (user_id, limit)
    )
    for row in cursor.fetchall():
        events.append({
            "type": "dislike",
            "book_id": row["book_id"],
            "details": "Disliked recommendation",
            "timestamp": row["created_at"]
        })

    conn.close()

    # Sort descending by timestamp
    events.sort(key=lambda x: str(x.get("timestamp") or ""), reverse=True)
    events = events[:limit]

    # Attach book objects
    for ev in events:
        ev["book"] = engine.get_book(ev["book_id"])

    return events

# ================= 5. RECOMMENDATION INSIGHTS (Section 8.D) =================
@router.get("/insights")
def get_user_insights(user_id: str):
    """
    Returns authentic behavioural telemetry and affinity analytics for dashboard.
    """
    engine = get_engine()
    summary = engine.get_user_profile_summary(user_id)
    return {
        "user_id": user_id,
        "profile_summary": summary,
        "engine_status": "Online & Adaptive",
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }

# ================= 6. LIBRARY & HISTORY (Existing preserved) =================
@router.get("/library")
def get_user_library(user_id: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT book_id, status, updated_at FROM user_library WHERE user_id = ? ORDER BY updated_at DESC", (user_id,))
    rows = cursor.fetchall()

    cursor.execute("SELECT book_id, rating FROM user_ratings WHERE user_id = ?", (user_id,))
    ratings_dict = {r["book_id"]: float(r["rating"]) for r in cursor.fetchall()}

    cursor.execute("SELECT book_id, action FROM user_interactions WHERE user_id = ?", (user_id,))
    interactions_rows = cursor.fetchall()
    likes = set(r["book_id"] for r in interactions_rows if r["action"] == "like")
    dislikes = set(r["book_id"] for r in interactions_rows if r["action"] == "dislike")
    purchases = set(r["book_id"] for r in interactions_rows if r["action"] == "purchase")

    cursor.execute("SELECT book_id FROM disliked_recommendations WHERE user_id = ?", (user_id,))
    explicit_dislikes = set(r["book_id"] for r in cursor.fetchall()) | dislikes

    conn.close()

    engine = get_engine()
    library_items = []
    for r in rows:
        bid = r["book_id"]
        book = engine.get_book(bid)
        if book:
            item = dict(book)
            item["library_status"] = r["status"]
            item["library_updated_at"] = r["updated_at"]
            item["user_rating"] = ratings_dict.get(bid)
            item["is_liked"] = bid in likes
            item["is_disliked"] = bid in explicit_dislikes
            item["is_purchased"] = bid in purchases
            library_items.append(item)

    rated_items = []
    for bid, rating_val in ratings_dict.items():
        book = engine.get_book(bid)
        if book:
            item = dict(book)
            item["user_rating"] = rating_val
            item["is_liked"] = bid in likes
            item["is_disliked"] = bid in explicit_dislikes
            rated_items.append(item)

    return {
        "saved": [b for b in library_items if b["library_status"] == "saved"],
        "reading": [b for b in library_items if b["library_status"] == "reading"],
        "read": [b for b in library_items if b["library_status"] == "read"],
        "rated": rated_items,
        "likes": [engine.get_book(bid) for bid in likes if engine.get_book(bid)],
        "purchases": [engine.get_book(bid) for bid in purchases if engine.get_book(bid)],
        "dislikes": [engine.get_book(bid) for bid in explicit_dislikes if engine.get_book(bid)]
    }

@router.post("/library")
def update_library(user_id: str, data: LibraryInput):
    conn = get_db()
    cursor = conn.cursor()
    if data.status == "remove":
        cursor.execute("DELETE FROM user_library WHERE user_id = ? AND book_id = ?", (user_id, data.book_id))
    else:
        cursor.execute(
            "INSERT INTO user_library (user_id, book_id, status, updated_at) VALUES (?, ?, ?, CURRENT_TIMESTAMP) "
            "ON CONFLICT(user_id, book_id) DO UPDATE SET status=excluded.status, updated_at=CURRENT_TIMESTAMP",
            (user_id, data.book_id, data.status)
        )
        if data.status == "read":
            cursor.execute(
                "INSERT INTO reading_history (user_id, book_id, finished_at, notes) VALUES (?, ?, CURRENT_TIMESTAMP, ?)",
                (user_id, data.book_id, "Completed reading via My Library")
            )

    conn.commit()
    conn.close()
    return {"message": f"Library status updated to '{data.status}' for book {data.book_id}"}

@router.post("/interactions")
def log_interaction(user_id: str, data: InteractionInput):
    weight_map = {
        "like": 1.2,
        "dislike": -1.5,
        "view": 0.1,
        "purchase": 2.0
    }
    weight = data.weight if data.weight is not None else weight_map.get(data.action, 0.5)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO user_interactions (user_id, book_id, action, weight) VALUES (?, ?, ?, ?)",
        (user_id, data.book_id, data.action, weight)
    )
    conn.commit()
    conn.close()
    return {"message": f"Logged interaction '{data.action}' (weight: {weight})"}

@router.get("/history")
def get_reading_history(user_id: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, book_id, finished_at, notes FROM reading_history WHERE user_id = ? ORDER BY finished_at DESC",
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()

    engine = get_engine()
    history = []
    for r in rows:
        book = engine.get_book(r["book_id"])
        if book:
            history.append({
                "id": r["id"],
                "book": book,
                "finished_at": r["finished_at"],
                "notes": r["notes"]
            })
    return history

@router.post("/history")
def add_reading_history(user_id: str, data: HistoryInput):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO reading_history (user_id, book_id, finished_at, notes) VALUES (?, ?, CURRENT_TIMESTAMP, ?)",
        (user_id, data.book_id, data.notes or "Finished reading")
    )
    cursor.execute(
        "INSERT INTO user_library (user_id, book_id, status, updated_at) VALUES (?, ?, 'read', CURRENT_TIMESTAMP) "
        "ON CONFLICT(user_id, book_id) DO UPDATE SET status='read', updated_at=CURRENT_TIMESTAMP",
        (user_id, data.book_id)
    )
    conn.commit()
    conn.close()
    return {"message": "Book added to reading history"}
