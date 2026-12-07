@echo off
setlocal
cd /d "%~dp0"
title CivicLink
where python >nul 2>nul || (echo Python 3.10 or newer is required: https://www.python.org/downloads/ & pause & exit /b 1)
rem Node.js is only needed if the built website is missing.
if not exist "frontend\dist\index.html" (
  where npm >nul 2>nul || (echo Node.js 18 or newer is required: https://nodejs.org/ & pause & exit /b 1)
)

if not exist ".venv\Scripts\python.exe" (
  echo [1/5] Creating Python environment...
  python -m venv .venv || goto :failed
)
set PY="%~dp0.venv\Scripts\python.exe"

echo [2/5] Installing backend packages (first run needs internet)...
%PY% -m pip install -q -r backend\requirements.txt || goto :failed

echo [3/5] Preparing database and government accounts...
%PY% backend\manage.py migrate -v0 || goto :failed
%PY% backend\manage.py setup_civiclink || goto :failed

if not exist "frontend\dist\index.html" (
  echo [4/5] Building the website ^(first run only^)...
  pushd frontend
  call npm ci --no-audit --no-fund || goto :failed
  call npm run build || goto :failed
  popd
)

echo [5/5] CivicLink is running at http://127.0.0.1:8000
echo Keep this window open. Press Ctrl+C to stop. Your data is saved.
start "" cmd /c "timeout /t 4 >nul & start http://127.0.0.1:8000"
%PY% backend\manage.py runserver 127.0.0.1:8000
goto :eof

:failed
echo.
echo Something failed. Read the message above.
pause
exit /b 1
