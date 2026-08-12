@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"

REM ============================================================
REM  AI Interviewer - dev launcher
REM
REM  Opens one window per service, then stays here as the control
REM  window. Answering Y at the prompt closes every window this
REM  script opened; answering N leaves them running and exits
REM  only this one.
REM
REM  Two implementation notes, both learned the hard way:
REM
REM  1. Shutdown is by PID, not by window title. On Windows 11 a
REM     console window's title belongs to the terminal HOST
REM     (WindowsTerminal.exe), so `taskkill /FI "WINDOWTITLE eq ..."`
REM     can take down the entire terminal - control window and
REM     unrelated tabs included.
REM
REM  2. The launch calls live in :subroutines, not inside
REM     `if defined X ( ... )` blocks. The PowerShell expression
REM     contains parentheses, which would close the IF block early.
REM
REM  Usage:  start.bat          launch the gateway + shell
REM          start.bat m15      launch M15 alone (:8115 + :5215)
REM          start.bat check    verify prerequisites, launch nothing
REM ============================================================

set "API_PORT=8000"
set "WEB_PORT=5173"
set "BACKEND_PID="
set "FRONTEND_PID="
set "MODE=full"
if /i "%~1"=="check" set "MODE=check"
if /i "%~1"=="m15"   set "MODE=m15"

if /i "%MODE%"=="m15" (
    set "API_PORT=8115"
    set "WEB_PORT=5215"
)

echo.
echo  ==========================================================
echo   AI Interviewer - development environment
echo  ==========================================================
echo.

REM ---------- prerequisites -----------------------------------

set "BACKEND_OK="
set "FRONTEND_OK="

if exist "Backend\.venv\Scripts\python.exe" (
    set "BACKEND_OK=1"
    echo   [ok]      backend      venv found
) else (
    echo   [MISSING] backend      no venv at Backend\.venv
    echo                          create it with:
    echo                            cd Backend
    echo                            python -m venv .venv
    echo                            .venv\Scripts\python -m pip install -e ".[dev]"
)

if exist "Frontend\node_modules" (
    set "FRONTEND_OK=1"
    echo   [ok]      frontend     node_modules found
) else (
    echo   [MISSING] frontend     dependencies not installed
    echo                          run: cd Frontend ^&^& npm install
)

if defined BACKEND_OK (
    if exist "Backend\dev.db" (
        echo   [ok]      database     dev.db found
    ) else (
        echo   [empty]   database     no dev.db yet - every page will be blank
        echo                          seed demo data with:
        echo                            cd Backend
        echo                            .venv\Scripts\python seed.py
    )
)

echo.

if not defined BACKEND_OK if not defined FRONTEND_OK goto NOTHING_TO_RUN
if /i "%MODE%"=="check" goto CHECK_DONE

REM ---------- launch ------------------------------------------

if /i "%MODE%"=="m15" (
    echo   Starting M15 Company Guider alone...
) else (
    echo   Starting the full stack...
)
echo.

if defined BACKEND_OK  call :LAUNCH_BACKEND
if defined FRONTEND_OK call :LAUNCH_FRONTEND

echo.
echo  ----------------------------------------------------------
echo   This is the control window. Keep it open.
echo  ----------------------------------------------------------
echo.

REM ---------- control prompt ----------------------------------

:PROMPT
set "ANSWER="
set /p "ANSWER=  Close all service windows? (Y/N): "
if /i "!ANSWER!"=="Y"   goto SHUTDOWN
if /i "!ANSWER!"=="YES" goto SHUTDOWN
if /i "!ANSWER!"=="N"   goto LEAVE
if /i "!ANSWER!"=="NO"  goto LEAVE
echo   Please answer Y or N.
goto PROMPT

:SHUTDOWN
echo.
echo   Closing services...
if defined BACKEND_PID  call :KILL_ONE "backend " !BACKEND_PID!
if defined FRONTEND_PID call :KILL_ONE "frontend" !FRONTEND_PID!
echo.
echo   Done.
timeout /t 2 /nobreak >nul
exit /b 0

:LEAVE
echo.
echo   Leaving services running.
if defined BACKEND_PID  echo     backend   pid !BACKEND_PID!
if defined FRONTEND_PID echo     frontend  pid !FRONTEND_PID!
echo.
echo   Close their windows manually, or:  taskkill /PID ^<pid^> /T /F
echo.
timeout /t 4 /nobreak >nul
exit /b 0

:NOTHING_TO_RUN
echo   Nothing can be started. Fix the items above and re-run.
echo.
pause
exit /b 1

:CHECK_DONE
echo   Check mode - nothing was launched.
echo.
exit /b 0

REM ============================================================
REM  Subroutines
REM ============================================================

:LAUNCH_BACKEND
if /i "%MODE%"=="m15" (
    set "APP=backend_M15_Company_Guider.app:app"
) else (
    set "APP=gateway.main:app"
)
set "PSCMD=$p = Start-Process cmd.exe -ArgumentList '/k','.venv\Scripts\python.exe -m uvicorn !APP! --reload --port %API_PORT%' -WorkingDirectory '%CD%\Backend' -PassThru; $p.Id"
for /f "usebackq delims=" %%i in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "!PSCMD!"`) do set "BACKEND_PID=%%i"
if defined BACKEND_PID (
    echo     API          http://127.0.0.1:%API_PORT%      [pid !BACKEND_PID!]
    echo     API docs     http://127.0.0.1:%API_PORT%/docs
) else (
    echo     backend      FAILED to launch
)
exit /b 0

:LAUNCH_FRONTEND
if /i "%MODE%"=="m15" (
    set "NPMCMD=npm run dev --workspace @ai/m15-company-guider"
) else (
    set "NPMCMD=npm run dev"
)
set "PSCMD=$p = Start-Process cmd.exe -ArgumentList '/k','!NPMCMD!' -WorkingDirectory '%CD%\Frontend' -PassThru; $p.Id"
for /f "usebackq delims=" %%i in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "!PSCMD!"`) do set "FRONTEND_PID=%%i"
if defined FRONTEND_PID (
    echo     web          http://localhost:%WEB_PORT%      [pid !FRONTEND_PID!]
) else (
    echo     frontend     FAILED to launch
)
exit /b 0

:KILL_ONE
REM  %~1 = label, %2 = pid
taskkill /PID %2 /T /F >nul 2>&1
if errorlevel 1 (
    echo     %~1     already closed
) else (
    echo     %~1     closed  [pid %2]
)
exit /b 0
