@echo off
setlocal EnableDelayedExpansion
set "REPO_ROOT=%~dp0"
cd /d "%REPO_ROOT%"
title Launching ASTRA...

echo.
echo ================================================
echo   ASTRA Startup Sequence - Local Mode
echo ================================================
echo.

REM === Step 1: Check if Ollama is running ===
echo Checking for Ollama service...
tasklist /FI "IMAGENAME eq ollama.exe" | find /I "ollama.exe" >NUL
if %ERRORLEVEL%==0 (
    echo ✅ Ollama service already running.
) else (
    echo ⚙️  Ollama not detected. Starting service...
    start "" ollama serve
    echo Waiting for Ollama to initialize...
    set /A retries=0
:wait_loop
    curl -s http://localhost:11434/api/tags >NUL 2>&1
    if %ERRORLEVEL%==0 (
        echo ✅ Ollama API is live.
    ) else (
        set /A retries+=1
        if !retries! GEQ 15 (
            echo ❌ Ollama failed to start after 15 attempts.
            echo Please start Ollama manually and rerun this script.
            pause
            exit /b
        )
        timeout /t 2 >NUL
        goto wait_loop
    )
)

REM === Step 2: Activate Python virtual environment ===
if exist ".venv312\Scripts\activate.bat" (
    echo Activating virtual environment...
    call .venv312\Scripts\activate.bat
) else (
    echo ❌ Virtual environment not found. Please run setup first.
    pause
    exit /b
)

if not exist ".env" (
    if exist ".env.example" (
        echo [.env] not found. Copying defaults from .env.example ...
        copy /Y ".env.example" ".env" >nul
        echo     Update .env to match your local paths.
    ) else (
        echo ❌ Missing .env and .env.example. Cannot continue.
        pause
        exit /b
    )
)

REM === Step 3: Start ASTRA console ===
echo 🚀 Launching ASTRA Interface...
python -m ui.astra_app
if %ERRORLEVEL% NEQ 0 (
    echo ❌ ASTRA failed to start. Check logs under data\logs.
    pause
    exit /b
)

echo ================================================
echo   ASTRA exited cleanly.
echo ================================================
pause
exit /b
