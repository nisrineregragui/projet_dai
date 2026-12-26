@echo off
cd /d "%~dp0"
set DVC_NO_ANALYTICS=true
set DVC_SITE_CACHE_DIR=%CD%\.dvc\tmp\site
if not exist .venv\ready-v1 (
 echo Lancer Demarrer.cmd une premiere fois avant le suivi.
 pause
 exit /b 1
)
if exist .ops\Scripts\mlflow.exe set "PATH=%CD%\.ops\Scripts;%PATH%"
where dvc >nul 2>nul || goto outils
where mlflow >nul 2>nul || goto outils
for %%A in (mlflow.exe) do set "TRACKER=%%~$PATH:A"
set "PATH=%CD%\.venv\Scripts;%PATH%"
dvc repro --force || goto erreur
for %%A in ("%TRACKER%") do set "TRACKPY=%%~dpApython.exe"
if not exist "%TRACKPY%" for %%A in ("%TRACKER%") do set "TRACKPY=%%~dpA..\python.exe"
"%TRACKPY%" ops\track.py || goto erreur
echo Ouvrir http://127.0.0.1:5000
"%TRACKER%" ui --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5000
exit /b
:outils
echo Installer les outils de suivi selon le README.
:erreur
pause
