@echo off
setlocal EnableExtensions
chcp 65001 >nul

set "SCRIPT_DIR=%~dp0"
set "APP_PY=%SCRIPT_DIR%app.py"

if not exist "%APP_PY%" (
    echo [ERROR] Could not find "%APP_PY%"
    exit /b 1
)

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

rem Auto-check PySide6-Fluent-Widgets before launching
%PY_CMD% -c "import qfluentwidgets" >nul 2>&1
if errorlevel 1 (
    echo [INFO] PySide6-Fluent-Widgets not installed yet. Running setup_gui.cmd...
    call "%SCRIPT_DIR%setup_gui.cmd"
    if errorlevel 1 exit /b %ERRORLEVEL%
)

set "NEED_ELEVATE=1"
for %%A in (%*) do (
    if /I "%%~A"=="--user" set "NEED_ELEVATE=0"
)

if "%NEED_ELEVATE%"=="1" (
    net session >nul 2>&1
    if errorlevel 1 (
        echo [INFO] Launching HyperDow11 Fluent UI with Administrator privileges...
        powershell.exe -NoLogo -NoProfile -Command "Start-Process -FilePath 'cmd.exe' -ArgumentList '/c \"\"%~f0\" %*\"' -Verb RunAs -WindowStyle Hidden"
        exit /b %ERRORLEVEL%
    )
)

start "" %PY_CMD% "%APP_PY%"
exit /b 0
