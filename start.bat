@echo off
cd /d "%~dp0"

echo Starting the backend...
start "CC Match backend" cmd /k "uv run fastapi dev backend/app/main.py"

timeout /t 3 /nobreak >nul

echo Starting the website...
start "CC Match website" cmd /k "uv run streamlit run app.py"

where cloudflared >nul 2>nul
if %errorlevel%==0 (
    echo Starting the Cloudflare tunnel for https://cc-match.com ...
    start "Cloudflare tunnel" cmd /k "cloudflared tunnel run ccmatch"
)

echo Open http://localhost:8501
