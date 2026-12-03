@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0python\python.exe" (
    "%~dp0python\python.exe" -E -s "%~dp0start_demo.py" %*
    if errorlevel 1 pause
    exit /b
)
where py.exe >nul 2>nul
if not errorlevel 1 (
    py -3.11 -c "import sys" >nul 2>nul
    if not errorlevel 1 (
        py -3.11 start_demo.py %*
    ) else (
        py -3.12 start_demo.py %*
    )
) else (
    python start_demo.py %*
)
if errorlevel 1 pause
