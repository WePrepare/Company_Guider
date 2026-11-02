@echo off
REM ============================================================
REM  M15 - Company Guider, on its own.
REM
REM  This module's services only (PORTS.txt: API 8115, web 5215).
REM  No sibling repos, so the page renders in its degraded state
REM  and names the modules it would have used - which is the
REM  fastest way to check that degradation still works.
REM
REM  Usage:  start_company.bat          launch M15
REM          start_company.bat -Check   verify prerequisites only
REM ============================================================

cd /d "%~dp0"
REM Pull in the cards the cloud job collected while this PC was off. Never blocks the launch.
if /i not "%~1"=="-Check" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\sync_news.ps1"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\launch.ps1" -Only m15 -Title "M15 - Company Guider" %*
