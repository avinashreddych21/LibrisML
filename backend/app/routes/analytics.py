from fastapi import APIRouter
from pydantic import BaseModel

try:
    from ..recommender.engine import RecommenderEngine
except (ImportError, ValueError):
    from backend.app.recommender.engine import RecommenderEngine

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

_engine = None

def get_engine():
    global _engine
    if _engine is None:
        _engine = RecommenderEngine()
    return _engine

class SimulateInput(BaseModel):
    user_id: str
    book_id: int
    rating: float

@router.get("/evaluation")
def get_evaluation_metrics():
    engine = get_engine()
    return engine.evaluation_metrics

@router.get("/compare/{user_id}")
def compare_algorithms(user_id: str):
    engine = get_engine()

    popular_recs = engine.recommend_popular(user_id=user_id, n=10)
    content_recs = engine.recommend_content_based(user_id=user_id, n=10)
    collab_recs = engine.recommend_collaborative(user_id=user_id, n=10)
    hybrid_recs = engine.recommend_hybrid(user_id=user_id, alpha=0.5, n=10)

    pop_bids = set(b["book_id"] for b in popular_recs)
    cb_bids = set(b["book_id"] for b in content_recs)
    cf_bids = set(b["book_id"] for b in collab_recs)
    hyb_bids = set(b["book_id"] for b in hybrid_recs)

    all_union = pop_bids | cb_bids | cf_bids | hyb_bids
    overlap_count = len(pop_bids & cb_bids & cf_bids & hyb_bids)

    # Overlap matrix
    overlap_matrix = {
        "Popularity": {
            "Popularity": 10,
            "Content-Based": len(pop_bids & cb_bids),
            "Collaborative": len(pop_bids & cf_bids),
            "Hybrid": len(pop_bids & hyb_bids)
        },
        "Content-Based": {
            "Popularity": len(cb_bids & pop_bids),
            "Content-Based": 10,
            "Collaborative": len(cb_bids & cf_bids),
            "Hybrid": len(cb_bids & hyb_bids)
        },
        "Collaborative": {
            "Popularity": len(cf_bids & pop_bids),
            "Content-Based": len(cf_bids & cb_bids),
            "Collaborative": 10,
            "Hybrid": len(cf_bids & hyb_bids)
        },
        "Hybrid": {
            "Popularity": len(hyb_bids & pop_bids),
            "Content-Based": len(hyb_bids & cb_bids),
            "Collaborative": len(hyb_bids & cf_bids),
            "Hybrid": 10
        }
    }

    return {
        "user_id": user_id,
        "algorithms": {
            "popularity": {
                "name": "Popularity Baseline (WR)",
                "description": "Weighted average rating with Bayesian shrinkage on whole catalogue.",
                "books": popular_recs
            },
            "content": {
                "name": "Content-Based Filtering",
                "description": "TF-IDF profile vector matching book titles, authors, genres & tags.",
                "books": content_recs
            },
            "collaborative": {
                "name": "Item-based Collaborative Filtering",
                "description": "Mean-centred item cosine similarity computed over Goodbooks-10k rating matrix.",
                "books": collab_recs
            },
            "hybrid": {
                "name": "Hybrid Recommender (α=0.50)",
                "description": "Linear combination of normalized Content-Based and Collaborative scores.",
                "books": hybrid_recs
            }
        },
        "overlap_matrix": overlap_matrix,
        "total_unique_books_recommended": len(all_union),
        "common_overlap_count": overlap_count,
        "catalogue_diversity_summary": (
            f"Across the 4 methods, {len(all_union)} distinct titles were surfaced for this user. "
            f"The hybrid model bridges the {len(cb_bids & cf_bids)} book overlap between content and collaborative algorithms."
        )
    }

@router.post("/simulate")
def simulate_interaction(data: SimulateInput):
    engine = get_engine()
    return engine.simulate_interaction_update(
        user_id=data.user_id,
        new_book_id=data.book_id,
        new_rating=data.rating
    )

