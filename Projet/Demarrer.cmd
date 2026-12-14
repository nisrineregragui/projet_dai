@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv
if errorlevel 1 goto erreur
call .venv\Scripts\activate.bat
if not exist .venv\ready (
 python -m pip install -e . || goto erreur
 echo OK>.venv\ready
)
python -m streamlit run ui/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
:erreur
pause
