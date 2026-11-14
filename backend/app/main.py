import os
import sys
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure project root is in sys.path
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

try:
    from .database import init_db
    from .routes import books, users, recommendations, interactions, analytics
    from .recommender.engine import RecommenderEngine
except (ImportError, ValueError):
    from backend.app.database import init_db
    from backend.app.routes import books, users, recommendations, interactions, analytics
    from backend.app.recommender.engine import RecommenderEngine

engine_instance = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global engine_instance
    print("Application startup: Initializing database and warming up recommender engine...")
    init_db()
    # Initialize singleton engine
    engine_instance = RecommenderEngine()
    books._engine = engine_instance
    users._engine = engine_instance
    recommendations._engine = engine_instance
    interactions._engine = engine_instance
    analytics._engine = engine_instance
    print("Recommender system ready for requests!")
    yield
    print("Application shutdown.")

app = FastAPI(
    title="Personalized Book Recommendation System API",
    description="Machine Learning Powered Book Recommendation Engine using Goodbooks-10k dataset",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routes
app.include_router(books.router)
app.include_router(users.router)
app.include_router(recommendations.router)
app.include_router(interactions.router)
app.include_router(analytics.router)

@app.get("/")
def root():
    return {
        "status": "online",
        "system": "Personalized Book Recommendation System",
        "dataset": "Goodbooks-10k (10,000 books, 6M ratings)",
        "docs_url": "/docs"
    }

@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "database": "connected",
        "recommender_engine": "loaded",
        "algorithms": [
            "Popularity-Based (Bayesian Weighted Rating)",
            "Content-Based (TF-IDF + Cosine Similarity)",
            "Collaborative Filtering (Mean-Centred Item Cosine)",
            "Hybrid Recommender (Tunable Alpha Linear Blend)"
        ]
    }

