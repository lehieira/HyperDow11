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
    echo [ERROR] Python 3.10+ is required to build HyperDow11.exe.
    exit /b 1
)

echo [INFO] Installing build dependencies (PySide6-Fluent-Widgets + PyInstaller)...
%PY_CMD% -m pip install -r "%SCRIPT_DIR%requirements.txt"
if errorlevel 1 exit /b %ERRORLEVEL%

echo [INFO] Building standalone HyperDow11.exe via PyInstaller...
%PY_CMD% -m PyInstaller --clean --noconfirm "%SCRIPT_DIR%build.spec"
if errorlevel 1 exit /b %ERRORLEVEL%

echo [OK] Build complete: "%SCRIPT_DIR%dist\HyperDow11.exe"
exit /b 0
