@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv
if errorlevel 1 goto erreur
if not exist .venv\ready-v1 (
 .venv\Scripts\python.exe -m pip install ops\maintai-1.0.0-py3-none-any.whl || goto erreur
 echo OK>.venv\ready-v1
)
.venv\Scripts\python.exe start.py
if not errorlevel 1 exit /b
:erreur
pause
