@echo off
setlocal
cd /d "%~dp0"

REM ============================================================
REM  Dispatcher. The launchers are start_all.bat and
REM  start_company.bat; this file stays because README.md,
REM  PORTS.txt, dependencies.txt and two error screens in the
REM  web app all tell you to type `start.bat`. Renaming an entry
REM  point to tidy a directory is a bad trade.
REM
REM    start.bat            everything          -> start_all.bat
REM    start.bat company    this module only    -> start_company.bat
REM    start.bat m15        same thing
REM    start.bat check      prerequisites, launch nothing
REM
REM  What actually runs the services: scripts\launch.ps1
REM  What you add a service to:       scripts\services.txt
REM  What closes them again:          scripts\control.ps1
REM ============================================================

if /i "%~1"=="check"   goto CHECK
if /i "%~1"=="company" goto COMPANY
if /i "%~1"=="m15"     goto COMPANY
if /i "%~1"=="all"     goto ALL
if "%~1"==""           goto ALL
goto USAGE

:ALL
call "%~dp0start_all.bat"
exit /b %errorlevel%

:COMPANY
call "%~dp0start_company.bat"
exit /b %errorlevel%

:CHECK
call "%~dp0start_all.bat" -Check
exit /b %errorlevel%

:USAGE
echo.
echo   Unknown option "%~1".
echo.
echo     start.bat            everything
echo     start.bat company    M15 only  ^(same as start_company.bat^)
echo     start.bat check      verify prerequisites, launch nothing
echo.
exit /b 1
