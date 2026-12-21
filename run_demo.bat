@echo off
title Dukaan ka Maal — Inventory Optimizer
echo ========================================
echo   Dukaan ka Maal — Inventory Optimizer
echo ========================================
echo.

REM Load .env se API key (agar set nahi hai)
if not exist .env (
    echo [WARNING] .env file nahi mili!
    echo GROQ_API_KEY set karna zaroori hai chatbot ke liye.
    echo.
)

REM Dependencies check
python -c "import flask, numpy, requests, holidays, groq, dotenv" >nul 2>&1
if errorlevel 1 (
    echo Dependencies install kar raha hoon...
    python -m pip install flask numpy requests holidays groq python-dotenv
)

echo Server start kar raha hoon...
echo Browser 3 second mein khul jayega...
echo Band karne ke liye: Ctrl+C
echo.

start "" cmd /c "timeout /t 3 /nobreak >nul && start http://localhost:5000"

python app.py
pause