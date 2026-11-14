from fastapi import APIRouter, HTTPException, Query
from typing import Optional

try:
    from ..recommender.engine import RecommenderEngine
    from ..services.descriptions import get_or_fetch_book_description
except (ImportError, ValueError):
    from backend.app.recommender.engine import RecommenderEngine
    from backend.app.services.descriptions import get_or_fetch_book_description

router = APIRouter(prefix="/api/books", tags=["books"])

# We'll inject or use singleton engine
_engine = None

def get_engine():
    global _engine
    if _engine is None:
        _engine = RecommenderEngine()
    return _engine

@router.get("")
def list_books(
    q: Optional[str] = Query(None, description="Search term for title or author"),
    genre: Optional[str] = Query(None, description="Filter by genre"),
    sort_by: str = Query("popularity", description="Sort by: popularity, rating, votes, year_newest, year_oldest, title"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100)
):
    engine = get_engine()
    return engine.search_books(query=q or "", genre=genre or "", sort_by=sort_by, page=page, limit=limit)

@router.get("/genres")
def get_genres():
    engine = get_engine()
    genres_count = {}
    for b in engine.books_list:
        for g in b["genres"]:
            genres_count[g] = genres_count.get(g, 0) + 1
    
    sorted_genres = [
        {"genre": g, "count": count}
        for g, count in sorted(genres_count.items(), key=lambda x: x[1], reverse=True)
        if count >= 10
    ]
    return sorted_genres

@router.get("/{book_id}")
def get_book_details(book_id: int):
    engine = get_engine()
    book = engine.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    # Fetch or retrieve cached description
    book_copy = dict(book)
    desc_info = get_or_fetch_book_description(book_copy)
    book_copy["description"] = desc_info.get("description")
    book_copy["description_source"] = desc_info.get("source", "none")

    # Structured metadata summary if description is unavailable
    if not book_copy.get("description"):
        tags_preview = ", ".join(book_copy.get("tags", [])[:4])
        book_copy["summary"] = (
            f"An acclaimed {book_copy.get('primary_genre', 'Literary')} title by {book_copy.get('authors', 'Unknown')} "
            f"(published in {book_copy.get('original_publication_year', 'N/A')}). Explores themes of {tags_preview}."
        )
    else:
        book_copy["summary"] = book_copy["description"][:160] + ("..." if len(book_copy["description"]) > 160 else "")

    # Get top 6 similar books
    similar_recs = engine.top_similar_books.get(str(book_id), [])[:6]
    similar_books = []
    for s in similar_recs:
        sb = engine.get_book(s["book_id"])
        if sb:
            item = dict(sb)
            item["similarity"] = s["similarity"]
            similar_books.append(item)

    return {
        "book": book_copy,
        "similar_books": similar_books
    }

