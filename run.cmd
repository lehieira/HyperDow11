@echo off
setlocal EnableExtensions
chcp 65001 >nul

set "SCRIPT_DIR=%~dp0"
set "ENTRY_PY=%SCRIPT_DIR%hyperdow11.py"

if not exist "%ENTRY_PY%" (
    echo [ERROR] Could not find "%ENTRY_PY%"
    exit /b 1
)

rem Auto-detect Python interpreter (prefers Windows py launcher over Store stub)
set "PY_CMD="
where py >nul 2>&1
if not errorlevel 1 (
    py -3 --version >nul 2>&1
    if not errorlevel 1 set "PY_CMD=py -3"
)
if not defined PY_CMD (
    python --version >nul 2>&1
    if not errorlevel 1 set "PY_CMD=python"
)
if not defined PY_CMD (
    echo [ERROR] Python 3.9+ is required to run HyperDow11.
    echo         Install Python from https://www.python.org/downloads/windows/ and retry.
    exit /b 1
)

rem Skip UAC prompt for read-only / help flags
set "NEED_ELEVATE=1"
for %%A in (%*) do (
    if /I "%%~A"=="--verify" set "NEED_ELEVATE=0"
    if /I "%%~A"=="--dry-run" set "NEED_ELEVATE=0"
    if /I "%%~A"=="--list-options" set "NEED_ELEVATE=0"
    if /I "%%~A"=="-h" set "NEED_ELEVATE=0"
    if /I "%%~A"=="--help" set "NEED_ELEVATE=0"
)

if "%NEED_ELEVATE%"=="1" (
    net session >nul 2>&1
    if errorlevel 1 (
        echo [INFO] Requesting Administrator privileges for HyperDow11...
        powershell.exe -NoLogo -NoProfile -Command "Start-Process -FilePath 'cmd.exe' -ArgumentList '/k \"\"%~f0\" %*\"' -Verb RunAs"
        exit /b %ERRORLEVEL%
    )
)

%PY_CMD% "%ENTRY_PY%" %*
set "EXIT_CODE=%ERRORLEVEL%"
exit /b %EXIT_CODE%
