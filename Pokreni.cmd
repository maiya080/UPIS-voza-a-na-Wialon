@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv
    if errorlevel 1 goto problem
)
".venv\Scripts\python.exe" -c "import openpyxl,defusedxml,tzdata" >nul 2>nul
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto problem
)
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto problem
exit /b 0
:problem
echo Proverite da li je instaliran Python 3.10 ili noviji sa Tcl/Tk i Python Launcher-om.
echo Pri prvom pokretanju potreban je internet za instalaciju zavisnosti.
pause
exit /b 1
