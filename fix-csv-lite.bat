@echo off
setlocal EnableExtensions

set "ROOT=%~dp0"

if "%~1"=="" goto :usage

py -3 --version >nul 2>nul
if not errorlevel 1 (
    py -3 "%ROOT%fix_csv.py" --csv-only %*
    goto :done
)

python --version >nul 2>nul
if not errorlevel 1 (
    python "%ROOT%fix_csv.py" --csv-only %*
    goto :done
)

echo Python 3.10 or newer was not found.
set "RC=1"
goto :finish

:done
set "RC=%ERRORLEVEL%"

:finish
echo.
if not "%RC%"=="0" (
    echo Fehler: Verarbeitung fehlgeschlagen, Exit-Code %RC%.
) else (
    echo Fertig - CSV-only.
)
echo.
pause
exit /b %RC%

:usage
echo Drag one or more .csv files onto this file for CSV-only mode.
echo Or run: fix-csv-lite.bat "path\to\export.csv" [more.csv ...]
echo.
pause
exit /b 1
