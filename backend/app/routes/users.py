from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import json

try:
    from ..database import get_db, reset_demo_data
    from ..recommender.engine import RecommenderEngine
except (ImportError, ValueError):
    from backend.app.database import get_db, reset_demo_data
    from backend.app.recommender.engine import RecommenderEngine

router = APIRouter(prefix="/api/users", tags=["users"])

_engine = None

def get_engine():
    global _engine
    if _engine is None:
        _engine = RecommenderEngine()
    return _engine

class PreferenceUpdate(BaseModel):
    favorite_genres: List[str]
    favorite_authors: List[str]

class CreateUser(BaseModel):
    user_id: str
    name: str
    bio: Optional[str] = ""
    favorite_genres: Optional[List[str]] = []
    favorite_authors: Optional[List[str]] = []

@router.get("")
def list_users():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT user_id, name, bio, avatar, created_at FROM users ORDER BY CASE WHEN user_id = 'avinash' THEN 0 ELSE 1 END, created_at ASC")
    users = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return users

@router.post("")
def create_user(data: CreateUser):
    conn = get_db()
    cursor = conn.cursor()
    try:
        avatar = "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=150"
        cursor.execute(
            "INSERT INTO users (user_id, name, bio, avatar) VALUES (?, ?, ?, ?)",
            (data.user_id, data.name, data.bio, avatar)
        )
        cursor.execute(
            "INSERT INTO user_preferences (user_id, favorite_genres, favorite_authors) VALUES (?, ?, ?)",
            (data.user_id, json.dumps(data.favorite_genres), json.dumps(data.favorite_authors))
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        conn.close()
        raise HTTPException(status_code=400, detail=str(e))
    conn.close()
    return {"message": "User created successfully", "user_id": data.user_id}

@router.get("/{user_id}/profile")
def get_user_profile(user_id: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT user_id, name, bio, avatar, created_at FROM users WHERE user_id = ?", (user_id,))
    user_row = cursor.fetchone()
    conn.close()
    if not user_row:
        raise HTTPException(status_code=404, detail="User not found")
    
    user = dict(user_row)
    engine = get_engine()
    stats = engine.get_user_profile_summary(user_id)
    return {
        "user": user,
        "profile_summary": stats
    }

@router.put("/{user_id}/preferences")
def update_preferences(user_id: str, data: PreferenceUpdate):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO user_preferences (user_id, favorite_genres, favorite_authors, updated_at) "
        "VALUES (?, ?, ?, CURRENT_TIMESTAMP) "
        "ON CONFLICT(user_id) DO UPDATE SET favorite_genres=excluded.favorite_genres, favorite_authors=excluded.favorite_authors, updated_at=CURRENT_TIMESTAMP",
        (user_id, json.dumps(data.favorite_genres), json.dumps(data.favorite_authors))
    )
    conn.commit()
    conn.close()
    return {"message": "Preferences updated successfully"}

@router.post("/reset-demo")
def reset_demo():
    reset_demo_data()
    return {"message": "Demo data reset successfully"}

