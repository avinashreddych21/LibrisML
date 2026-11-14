from fastapi import APIRouter, HTTPException, Query
from typing import Optional

try:
    from ..recommender.engine import RecommenderEngine
except (ImportError, ValueError):
    from backend.app.recommender.engine import RecommenderEngine

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])

_engine = None

def get_engine():
    global _engine
    if _engine is None:
        _engine = RecommenderEngine()
    return _engine

@router.get("/{user_id}/for-you")
def get_for_you_recommendations(
    user_id: str,
    algorithm: str = Query("hybrid", description="hybrid, content, collaborative, popularity"),
    alpha: float = Query(0.5, ge=0.0, le=1.0, description="Hybrid blend weight for content (0.0=CF only, 1.0=CB only)"),
    limit: int = Query(10, ge=1, le=50)
):
    engine = get_engine()
    algo = algorithm.lower().strip()

    if algo == "hybrid":
        recs = engine.recommend_hybrid(user_id=user_id, alpha=alpha, n=limit)
    elif algo == "content":
        recs = engine.recommend_content_based(user_id=user_id, n=limit)
    elif algo == "collaborative":
        recs = engine.recommend_collaborative(user_id=user_id, n=limit)
    elif algo == "popularity":
        recs = engine.recommend_popular(user_id=user_id, n=limit)
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported algorithm '{algorithm}'")

    return {
        "user_id": user_id,
        "algorithm": algo,
        "alpha": alpha if algo == "hybrid" else None,
        "count": len(recs),
        "recommendations": recs
    }

@router.get("/{user_id}/because-you-liked")
def get_because_you_liked(
    user_id: str,
    book_id: Optional[int] = Query(None, description="Optional book ID to base similarity on"),
    limit: int = Query(6, ge=1, le=20)
):
    engine = get_engine()
    return engine.recommend_because_you_liked(user_id=user_id, book_id=book_id, n=limit)

@router.get("/{user_id}/popular")
def get_popular_recommendations(
    user_id: str,
    genre: Optional[str] = Query(None),
    limit: int = Query(10, ge=1, le=30)
):
    engine = get_engine()
    recs = engine.recommend_popular(user_id=user_id, genre=genre, n=limit)
    return {
        "user_id": user_id,
        "genre": genre or "All",
        "recommendations": recs
    }

@router.get("/{user_id}/discover-new")
def get_discover_new_recommendations(
    user_id: str,
    limit: int = Query(6, ge=1, le=20)
):
    engine = get_engine()
    recs = engine.recommend_discover_new(user_id=user_id, n=limit)
    return {
        "user_id": user_id,
        "recommendations": recs
    }

@router.get("/{user_id}/similar/{book_id}")
def get_similar_books(
    user_id: str,
    book_id: int,
    limit: int = Query(6, ge=1, le=20)
):
    engine = get_engine()
    return engine.recommend_because_you_liked(user_id=user_id, book_id=book_id, n=limit)

@router.post("/{user_id}/refresh")
def refresh_recommendations(
    user_id: str,
    algorithm: str = Query("hybrid"),
    alpha: float = Query(0.5, ge=0.0, le=1.0),
    limit: int = Query(10, ge=1, le=50)
):
    """
    Explicitly recalculates recommendation rankings using the latest saved
    ratings, library additions, likes, active viewing durations, and dislikes.
    """
    import datetime
    engine = get_engine()
    algo = algorithm.lower().strip()

    if algo == "hybrid":
        recs = engine.recommend_hybrid(user_id=user_id, alpha=alpha, n=limit)
    elif algo == "content":
        recs = engine.recommend_content_based(user_id=user_id, n=limit)
    elif algo == "collaborative":
        recs = engine.recommend_collaborative(user_id=user_id, n=limit)
    elif algo == "popularity":
        recs = engine.recommend_popular(user_id=user_id, n=limit)
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported algorithm '{algorithm}'")

    return {
        "user_id": user_id,
        "algorithm": algo,
        "refreshed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "count": len(recs),
        "recommendations": recs,
        "message": "Recommendations refreshed using latest profile interactions"
    }

