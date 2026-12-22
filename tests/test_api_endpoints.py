"""
tests/test_api_endpoints.py
---------------------------
Integration tests verifying FastAPI endpoints with ML backend.
"""

from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_health_check():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "algorithms" in data
    assert len(data["algorithms"]) == 4


def test_list_books():
    res = client.get("/api/books?limit=5")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 10000
    assert len(data["books"]) == 5


def test_list_users():
    res = client.get("/api/users")
    assert res.status_code == 200
    users = res.json()
    assert len(users) >= 3
    user_ids = [u["user_id"] for u in users]
    assert "avinash" in user_ids
    assert "aarav" in user_ids
    assert "priya" in user_ids
    assert "reviewer" in user_ids


def test_for_you_hybrid_recommendations():
    res = client.get("/api/recommendations/aarav/for-you?algorithm=hybrid&alpha=0.5&limit=5")
    assert res.status_code == 200
    data = res.json()
    assert data["user_id"] == "aarav"
    assert data["algorithm"] == "hybrid"
    assert len(data["recommendations"]) == 5
    for r in data["recommendations"]:
        assert r["algorithm"] == "Hybrid Recommender"
        assert "score" in r


def test_for_you_content_recommendations():
    res = client.get("/api/recommendations/aarav/for-you?algorithm=content&limit=5")
    assert res.status_code == 200
    data = res.json()
    assert data["algorithm"] == "content"
    assert len(data["recommendations"]) == 5
    for r in data["recommendations"]:
        assert r["algorithm"] == "Content-Based"


def test_for_you_collaborative_recommendations():
    res = client.get("/api/recommendations/aarav/for-you?algorithm=collaborative&limit=5")
    assert res.status_code == 200
    data = res.json()
    assert data["algorithm"] == "collaborative"
    assert len(data["recommendations"]) == 5
    for r in data["recommendations"]:
        assert r["algorithm"] == "Collaborative Filtering"


def test_evaluation_analytics_endpoint():
    res = client.get("/api/analytics/evaluation")
    assert res.status_code == 200
    data = res.json()
    assert "models" in data
    assert "ranking_metrics" in data


def test_simulate_interaction_endpoint():
    res = client.post("/api/analytics/simulate", json={
        "user_id": "aarav",
        "book_id": 10,
        "rating": 5.0
    })
    assert res.status_code == 200
    data = res.json()
    assert "before_recommendations" in data
    assert "after_recommendations" in data
    assert "profile_shift_summary" in data


def test_dislike_and_undo_endpoints():
    # 1. Dislike book 52
    res = client.post("/api/users/avinash/dislike", json={"book_id": 52})
    assert res.status_code == 200
    assert res.json()["disliked"] is True

    # 2. Verify book 52 is not in recommendations
    recs = client.get("/api/recommendations/avinash/for-you?limit=10").json()["recommendations"]
    assert 52 not in [b["book_id"] for b in recs]

    # 3. Undo dislike
    undo_res = client.delete("/api/users/avinash/dislike/52")
    assert undo_res.status_code == 200
    assert undo_res.json()["disliked"] is False


def test_toggle_like_endpoint():
    # Like
    res1 = client.post("/api/users/avinash/toggle-like", json={"book_id": 1})
    assert res1.status_code == 200
    assert res1.json()["liked"] is True

    # Unlike
    res2 = client.post("/api/users/avinash/toggle-like", json={"book_id": 1})
    assert res2.status_code == 200
    assert res2.json()["liked"] is False


def test_record_view_duration_endpoint():
    # Engaged view (20 seconds)
    res = client.post("/api/users/avinash/interactions/view-duration", json={
        "book_id": 4,
        "duration_seconds": 20.0
    })
    assert res.status_code == 200
    data = res.json()
    assert data["recorded"] is True
    assert data["action"] == "view_engaged"

    # Brief view (< 1.0s)
    res_brief = client.post("/api/users/avinash/interactions/view-duration", json={
        "book_id": 4,
        "duration_seconds": 0.5
    })
    assert res_brief.status_code == 200
    assert res_brief.json()["recorded"] is False


def test_activity_stream_endpoint():
    res = client.get("/api/users/avinash/activity?limit=10")
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    assert len(data) > 0
    for ev in data:
        assert "type" in ev
        assert "book_id" in ev
        assert "timestamp" in ev


def test_user_insights_endpoint():
    res = client.get("/api/users/avinash/insights")
    assert res.status_code == 200
    data = res.json()
    assert data["user_id"] == "avinash"
    assert "profile_summary" in data
    assert "positive_signals_count" in data["profile_summary"]


def test_refresh_recommendations_endpoint():
    res = client.post("/api/recommendations/avinash/refresh?algorithm=hybrid&limit=6")
    assert res.status_code == 200
    data = res.json()
    assert data["user_id"] == "avinash"
    assert "refreshed_at" in data
    assert len(data["recommendations"]) == 6
