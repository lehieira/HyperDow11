@echo off
setlocal EnableExtensions
chcp 65001 >nul

set "SCRIPT_DIR=%~dp0"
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
    echo [ERROR] Python 3.10+ is required. Install from https://www.python.org/downloads/windows/
    exit /b 1
)

echo [INFO] Installing HyperDow11 Fluent UI dependencies (PySide6-Fluent-Widgets)...
%PY_CMD% -m pip install -r "%SCRIPT_DIR%requirements.txt"
exit /b %ERRORLEVEL%
