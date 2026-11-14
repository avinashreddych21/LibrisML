@echo off
title LibrisML - Personalized Book Recommendation System
echo ==============================================================================
echo              LibrisML: Personalized Book Recommendation System
echo                 SRM University - AP  |  Department of CSE
echo ==============================================================================
echo.
echo [1/3] Checking environment...
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH! Please install Python 3.10+.
    pause
    exit /b 1
)

where npm >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js / npm is not installed or not in PATH! Please install Node.js 18+.
    pause
    exit /b 1
)

echo [OK] Python and Node.js detected.
echo.

echo [2/3] Starting FastAPI Backend on http://127.0.0.1:8000 ...
start "LibrisML Backend (FastAPI)" cmd /k "python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload"

timeout /t 3 /nobreak >nul

echo [3/3] Starting React 19 Frontend on http://localhost:5173 ...
start "LibrisML Frontend (React + Vite)" cmd /k "cd frontend && npm run dev"

timeout /t 2 /nobreak >nul

echo.
echo ==============================================================================
echo [SUCCESS] LibrisML is running!
echo Backend API Docs:   http://127.0.0.1:8000/docs
echo Web Application:    http://localhost:5173
echo ==============================================================================
echo.
echo Opening browser...
start http://localhost:5173
exit /b 0
