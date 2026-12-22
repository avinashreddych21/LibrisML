# LibrisML: Personalized Book Recommendation System using Machine Learning

[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/Frontend-React%2019%20%7C%20TypeScript-61DAFB.svg)](https://react.dev)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind-v4.0-38B2AC.svg)](https://tailwindcss.com)
[![Dataset](https://img.shields.io/badge/Dataset-Goodbooks--10k-orange.svg)](https://github.com/zygmuntz/goodbooks-10k)
[![Pytest](https://img.shields.io/badge/Tests-Pytest%20(52%20Passed)-brightgreen.svg)](tests/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An end-to-end, production-grade **Personalized Book Recommendation System** that learns dynamically from user preferences and reading behavior in real time. Built with a modular **Python Machine Learning engine (`ml/`)**, a high-performance **FastAPI asynchronous backend**, an indexed **SQLite persistence layer**, and an interactive **React 19 + TypeScript** web application.

<p align="center">
  <img src="report/figures/recommender_ui_dashboard.png" alt="LibrisML Recommendation System UI Dashboard" width="100%" />
</p>

Developed as the academic project for **CSE 303: Machine Learning** (Semester 3, Academic Year 2025–26) at the **Department of Computer Science and Engineering, SRM University -- AP**.

---

## 👥 Authors & Academic Credits

- **Course:** `CSE 303: Machine Learning`
- **Institution:** Department of Computer Science & Engineering, SRM University -- AP
- **Course Instructors:**
  - **Dr. Ch. Anil Carie**, Assistant Professor / Course Instructor
  - **Mr. Ajay Dilip Kumar Marapatla**, Course Faculty
- **Project Team Members:**
  1. **Marisa Amith Ratna** (`AP24110012110`)
  2. **Bhamumik Hinunia** (`AP24110010182`)
  3. **Chinthalacheruvu Avinash Reddy** (`AP24110010136`)
  4. **Saurav Shankar** (`AP24110010128`)

---

## 🚀 Key Features

- **Four Recommendation Paradigms:**
  - **Hybrid Ensemble Recommender:** Dynamically blends Content-Based and Collaborative Filtering scores via an interactive user slider ($\alpha \in [0.0, 1.0]$).
  - **Content-Based Filtering:** 6,000-feature TF-IDF document vectors with sublinear scaling, mean-centered user taste vectors, and explicit negative similarity repulsion.
  - **Item-Based Collaborative Filtering:** Adjusted cosine item-item similarity matrix computing $k$-nearest neighbors across 53,000+ real reader rating patterns.
  - **Bayesian Weighted Rating (WR):** IMDb-style Bayesian quantile formula ($m=250$, $C=3.92$) establishing a solid popularity baseline without cold-start anomalies.
- **Focus-Aware Behavioral Telemetry:**
  - Client-side active viewing duration tracked via the HTML5 **Page Visibility API** (`document.visibilitychange`). Automatically freezes when switching browser tabs or minimizing the window.
  - Noise filter for accidental clicks ($< 1.0$s discarded), 300s saturation cap, and engagement boosts ($+0.40$ weight for sessions $\ge 15.0$s).
- **Multi-Modal Interaction Signal Processing:**
  - Maps explicit 1-to-5 star deviations ($+2.0$ to $-2.0$), like/save bookmarks ($+1.2, +1.0$), active reads ($+0.4$), and negative dislike feedback ($-1.5$ with duplicate penalty) into real-time taste vector updates.
- **Explainable AI ("Why this?"):**
  - Transparent model attribution tags detailing the exact percentage contribution of Content-Based and Collaborative components.
- **Authentic External ISBN Metadata:**
  - Live ISBN-10/13 caching pipeline fetching authentic book synopses from OpenLibrary and Google Books APIs with zero hallucinations.
- **Interactive Multi-Profile Switcher:**
  - Switch between active user profiles (*Avinash*, *Aarav Sharma*, *Priya Patel*, *Prof. Reviewer*) to demonstrate real-time profile adaptations.

---

## 🏗️ System Architecture

<p align="center">
  <img src="report/figures/system_architecture.png" alt="LibrisML System Architecture" width="100%" />
</p>

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        React 19 + TypeScript UI                        │
│  - Catalog Explorer (Search, Filter, Verified ISBN Badges, Pagination) │
│  - For You (Dynamic Re-ranking, Algorithm Switcher, Alpha Slider)     │
│  - Book Modal (Active Dwell Timer, Synopsis, Multi-Modal Feedback)    │
│  - ML Insights & Demo (RMSE Comparison Charts, Live Simulation)        │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ HTTP / REST APIs (/api/*)
┌───────────────────────────────────▼────────────────────────────────────┐
│                       FastAPI Application Service                      │
│  - /api/books (Catalog Search, Filter, Verified ISBN Details)          │
│  - /api/recommendations (Hybrid, Content, CF, Popularity, Refresh)    │
│  - /api/users (Profiles, Library, History, Telemetry, Insights)        │
│  - /api/users/{id}/interactions/view-duration (Active Time Logger)    │
│  - /api/users/{id}/dislike & toggle-like (Feedback Handlers)          │
└─────────────────┬──────────────────────────────────┬───────────────────┘
                  │                                  │
┌─────────────────▼────────────────┐   ┌─────────────▼───────────────────┐
│        SQLite Database           │   │    Core Python ML Package       │
│  - users & user_preferences      │   │  - ml/data_preprocessing.py     │
│  - user_ratings (UNIQUE u_id,b)  │   │  - ml/content_based.py          │
│  - user_library (saved/read)     │   │  - ml/collaborative_filtering.py│
│  - viewing_durations             │   │  - ml/hybrid_recommender.py     │
│  - disliked_recommendations      │   │  - ml/interactions.py (Weights) │
│  - book_descriptions_cache       │   │  - ml/recommend.py & evaluate.py│
└──────────────────────────────────┘   └─────────────────────────────────┘
```

---

## 📊 Offline Benchmark Evaluation Results

<p align="center">
  <img src="report/figures/model_rmse_comparison.png" alt="Model Predictive Accuracy RMSE Comparison" width="85%" />
</p>

Evaluated on the **Goodbooks-10k** dataset ($10,000$ books, $53,424$ users, $5,976,479$ ratings, $98.88\%$ matrix sparsity) using a leak-free 80/20 train/test partition ($N_{\text{test}} = 223,481$ ratings):

### Predictive Accuracy (Held-Out Test RMSE)

| Model / Baseline | Paradigm | Test RMSE | Error Reduction vs. Baseline |
| :--- | :--- | :---: | :---: |
| **Global Mean** | Empirical Baseline | 1.0037 | Baseline (0.00%) |
| **Item Mean** | Item-Level Baseline | 0.9702 | $-3.34\%$ |
| **User Mean** | User-Level Baseline | 0.8926 | $-11.07\%$ |
| **Content-Based** | Machine Learning (6k TF-IDF) | 0.8672 | $-13.60\%$ |
| **Item-based CF** | Collaborative Filtering (Adj. Cosine) | 0.8474 | $-15.57\%$ |
| **Hybrid Recommender (Ours)** | **Convex Ensemble ($\alpha=0.50$)** | **0.8231** | **$-18.00\%$** |

### Ranking & Catalog Discovery Metrics

| Metric | Measured Value | Relevance Threshold |
| :--- | :---: | :--- |
| **Precision@10** | **9.30%** | $\ge 4.0$ Stars in test set |
| **Recall@10** | **6.44%** | Captured held-out relevant books |
| **Catalogue Coverage** | **6.73%** | 673+ unique titles surfaced |
| **Popularity Bias** | **4.90%** | Recommendations from top-100 bestsellers |
| **Evaluation Matrix Sparsity** | **98.88%** | 10,000 user evaluation cohort |

> **Key Takeaway:** The low Popularity Bias of **4.90%** proves that LibrisML effectively breaks filter bubbles, surfacing over 95% of recommendations from the catalog's diverse long-tail titles rather than over-recommending popular bestsellers.

---

## ⚡ Quick Start Guide

### Prerequisites
- **Python 3.10+** (with `pip`)
- **Node.js 18+** (with `npm`)

---

### Option 1: 1-Click Launch (Windows)

Simply double-click the included batch script or run in terminal:
```cmd
run_app.bat
```
This automatically starts the FastAPI backend, launches the React frontend, and opens `http://localhost:5173` in your default browser!

*(On Linux / macOS, run `./start.sh`)*

---

### Option 2: Manual Step-by-Step Setup

#### 1. Clone the Repository
```bash
git clone https://github.com/YOUR_USERNAME/recommendation-system.git
cd recommendation-system
```

#### 2. Setup & Start Backend (FastAPI)
```bash
# Install Python dependencies
pip install -r backend/requirements.txt

# Start backend server
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
*Backend API Docs will be live at: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)*

#### 3. Setup & Start Frontend (React + Vite)
In a new terminal:
```bash
cd frontend

# Install dependencies (only needed once)
npm install

# Start development server
npm run dev
```
*Frontend application will be live at: [http://localhost:5173](http://localhost:5173)*

---

## 🧪 Running Automated Tests

A comprehensive suite of **52 unit and integration tests** verifies all recommendation math, behavioral learning triggers, API contracts, and database operations:

```bash
python -m pytest tests/ -v
```

All 52 tests execute in under 15 seconds with a **100% pass rate**.

---

## 📁 Repository Structure

```text
recommendation-system/
├── backend/                  # FastAPI Application Service
│   ├── app/
│   │   ├── database/         # SQLite persistence & models
│   │   ├── recommender/      # ML engine bridge & services
│   │   ├── routes/           # REST endpoints (books, users, recs, etc.)
│   │   ├── services/         # External ISBN metadata enrichment
│   │   └── main.py           # Application entrypoint & lifespan
│   └── requirements.txt      # Python dependencies
├── frontend/                 # React 19 + TypeScript + Vite UI
│   ├── src/
│   │   ├── components/       # BookCard, BookModal, Navbar, etc.
│   │   ├── pages/            # Home, ForYou, Discover, Insights, Library
│   │   ├── services/         # Axios API clients
│   │   └── App.tsx           # Main application routing
│   ├── package.json          # Node dependencies
│   └── vite.config.ts        # Vite configuration & API proxy
├── ml/                       # Core Python Machine Learning Package
│   ├── data_preprocessing.py # Matrix constructors & feature engineering
│   ├── content_based.py      # TF-IDF & mean-centered taste vectors
│   ├── collaborative_filtering.py # Item-based adjusted cosine k-NN
│   ├── hybrid_recommender.py # Min-max scaling & alpha blend
│   ├── interactions.py       # Behavioral telemetry weights
│   ├── recommend.py          # Unified dispatch interface
│   └── evaluate.py           # Benchmark metrics calculation
├── data/                     # Goodbooks-10k datasets & precomputed matrices
│   ├── books.csv             # 10,000 catalog books
│   ├── books_processed.json  # Preprocessed metadata & genres
│   ├── ratings_sample.csv    # Evaluated ratings sample
│   ├── tfidf_matrix.npz      # 6,000-dimensional TF-IDF sparse matrix
│   ├── top_similar_books.json# Precomputed item-item similarities
│   └── evaluation_metrics.json# Benchmark results
├── report/                   # Academic Project Report
│   ├── Project_Report.tex    # Full LaTeX report (CSE 303 format)
│   ├── generate_report_figures.py # Matplotlib diagram generator
│   └── figures/              # 10 high-resolution report diagrams
├── scripts/                  # Data engineering utilities
│   ├── download_data.py      # Dataset downloader
│   └── prepare_data.py       # Preprocessing runner
├── tests/                    # Pytest test suite (52 tests)
├── .gitignore                # Git ignore configuration
├── LICENSE                   # MIT License
├── README.md                 # Project documentation
├── run_app.bat               # Windows 1-click launcher
└── start.sh                  # Linux/macOS launcher
```

---

## 📡 REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/books` | Search catalog with pagination, genre filters, and sort options |
| `GET` | `/api/books/{book_id}` | Fetch detailed book metadata, community tags, and cached synopsis |
| `GET` | `/api/recommendations` | Get personalized recommendations (`model=hybrid`, `content`, `collaborative`, `popular`) |
| `GET` | `/api/users/{user_id}/profile` | Retrieve user preferences, taste clusters, and reading stats |
| `POST` | `/api/users/{id}/interactions/view-duration` | Ingest focus-aware active reading duration |
| `POST` | `/api/users/{id}/rate` | Record explicit 1–5 star rating and trigger dynamic re-ranking |
| `POST` | `/api/users/{id}/dislike` | Apply negative feedback penalty and filter book |
| `GET` | `/api/analytics/model-performance` | Fetch offline benchmark metrics (RMSE, Precision, Recall, Coverage) |

---

## 📜 Academic Project Report

The complete academic project report formatted strictly according to the **SRM University -- AP Guidelines** is located in [`report/Project_Report.tex`](report/Project_Report.tex). It includes:
- Cover Page & Official Course Certificate
- Detailed Mathematical Formulations & Derivations
- Literature Survey & Problem Assumptions
- 10 High-Resolution Diagrams & Benchmark Curves

---

## 📄 License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.
