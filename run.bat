@echo off
setlocal EnableExtensions
cd /d "%~dp0"

rem 1) Portable runtime shipped next to this file.
if exist "%~dp0python\pythonw.exe" (
    start "" "%~dp0python\pythonw.exe" "%~dp0totk_saves.py"
    exit /b 0
)

rem 2) The Python launcher, preferring 3.12 and then any 3.x.
where pyw >nul 2>nul
if not errorlevel 1 (
    pyw -3.12 -c "import tkinter" >nul 2>nul
    if not errorlevel 1 (
        start "" pyw -3.12 "%~dp0totk_saves.py"
        exit /b 0
    )
    pyw -3 -c "import tkinter" >nul 2>nul
    if not errorlevel 1 (
        start "" pyw -3 "%~dp0totk_saves.py"
        exit /b 0
    )
)

rem 3) pythonw on PATH.
where pythonw >nul 2>nul
if not errorlevel 1 (
    pythonw -c "import tkinter" >nul 2>nul
    if not errorlevel 1 (
        start "" pythonw "%~dp0totk_saves.py"
        exit /b 0
    )
)

echo.
echo   TotK Save Manager could not find a Python 3 with Tk support.
echo.
echo   Install Python 3 from python.org (keep "tcl/tk" checked), or put a
echo   portable runtime in the "python" folder next to this file.
echo.
pause
exit /b 1
