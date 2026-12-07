@echo off
setlocal EnableExtensions

set "ROOT=%~dp0"
set "PYTHON_CMD="

py -3 --version >nul 2>nul
if not errorlevel 1 set "PYTHON_CMD=py -3"

if not defined PYTHON_CMD (
    python --version >nul 2>nul
    if not errorlevel 1 set "PYTHON_CMD=python"
)

if not defined PYTHON_CMD (
    echo Python 3.10 or newer was not found.
    pause
    exit /b 1
)

if exist "%ROOT%.venv\Scripts\python.exe" (
    echo .venv already exists.
) else (
    echo Creating .venv ...
    %PYTHON_CMD% -m venv "%ROOT%.venv"
    if errorlevel 1 goto :error
)

echo Installing dependencies ...
"%ROOT%.venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r "%ROOT%requirements.txt"
if errorlevel 1 goto :error

echo.
echo Setup complete. Run: fix-csv.bat "localdata\export.csv"
echo.
pause
exit /b 0

:error
echo.
echo Setup failed.
pause
exit /b 1
