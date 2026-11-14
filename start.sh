#!/usr/bin/env bash
# ==============================================================================
# LibrisML: Personalized Book Recommendation System Launcher
# ==============================================================================
set -e

echo "=============================================================================="
echo "             LibrisML: Personalized Book Recommendation System"
echo "                SRM University - AP  |  Department of CSE"
echo "=============================================================================="

# Check requirements
command -v python3 >/dev/null 2>&1 || { echo >&2 "[ERROR] Python 3 required. Aborting."; exit 1; }
command -v npm >/dev/null 2>&1 || { echo >&2 "[ERROR] Node.js / npm required. Aborting."; exit 1; }

echo "[1/2] Starting FastAPI Backend on http://127.0.0.1:8000 ..."
python3 -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload &
BACKEND_PID=$!

echo "[2/2] Starting React Frontend on http://localhost:5173 ..."
cd frontend && npm run dev &
FRONTEND_PID=$!

cleanup() {
    echo ""
    echo "Stopping servers..."
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo ""
echo "=============================================================================="
echo "[SUCCESS] LibrisML running!"
echo "Backend Docs:    http://127.0.0.1:8000/docs"
echo "Frontend App:    http://localhost:5173"
echo "Press Ctrl+C to stop both servers."
echo "=============================================================================="

wait
