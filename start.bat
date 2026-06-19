@echo off
title Subtitle Proofreading Tool
cd /d "%~dp0"

echo ============================================
echo   Subtitle Proofreading Tool
echo ============================================
echo.

REM Start backend server
echo [1/2] Starting server...
start "Subtitle Server" python backend\server.py

REM Wait for server to be ready
echo [2/2] Waiting for server...
setlocal enabledelayedexpansion
set "READY="
for /l %%i in (1,1,15) do (
    >nul 2>&1 curl.exe -s http://localhost:8015 && (
        set READY=1
        goto :SERVER_READY
    )
    >nul ping -n 2 127.0.0.1
)
:SERVER_READY
endlocal
if not defined READY (
    echo [WARN] Server may not be ready, opening browser anyway...
) else (
    echo [OK] Server is ready!
)

REM Open browser
start http://localhost:8015
echo.
echo Browser opened. Close the [Subtitle Server] window to stop.
echo.
timeout /t 3 /nobreak >nul
exit
