@echo off
title The Daily Brief - News Agent
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"

echo.
echo  ==========================================
echo    THE DAILY BRIEF - making today's paper
echo  ==========================================
echo.

where python >nul 2>nul
if errorlevel 1 (
  echo  Python is not installed or not in PATH.
  echo  Install it from https://www.python.org/downloads/  and tick "Add Python to PATH".
  echo.
  pause
  exit /b 1
)

rem ---- first run only: create a private Python environment and install packages ----
if not exist ".venv\Scripts\python.exe" (
  echo  First run: setting things up. This takes 1-3 minutes, only once...
  python -m venv .venv
  if errorlevel 1 (
    echo  Could not create the Python environment.
    pause
    exit /b 1
  )
)
if not exist ".venv\setup_done.txt" (
  ".venv\Scripts\python.exe" -m pip install --upgrade pip -q
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt -q
  if errorlevel 1 (
    echo  Installing packages failed. Check your internet connection and try again.
    pause
    exit /b 1
  )
  echo done> ".venv\setup_done.txt"
  echo  Setup finished.
  echo.
)

rem ---- read API keys from api_keys.txt (optional) ----
if exist "api_keys.txt" (
  for /f "usebackq eol=# tokens=1,* delims==" %%a in ("api_keys.txt") do (
    if not "%%b"=="" set "%%a=%%b"
  )
)
if "%GROQ_API_KEY%%GEMINI_API_KEY%"=="" (
  echo  Note: no AI key found, so today's paper uses simple rules instead of AI.
  echo  To use AI, put your free Groq key in api_keys.txt - see README.
  echo.
)

rem ---- make the paper ----
".venv\Scripts\python.exe" -m agent.main
if errorlevel 1 (
  echo.
  echo  Something went wrong. Read the messages above.
  pause
  exit /b 1
)

echo.
echo  Opening your newspaper...
start "" "%~dp0docs\index.html"
timeout /t 6 >nul
