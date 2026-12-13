@echo off
setlocal
cd /d "%~dp0" || exit /b 1
where python >nul || (echo Python 3.13 ausente & exit /b 1)
where node >nul || (echo Node.js ausente & exit /b 1)
where npm.cmd >nul || (echo npm ausente & exit /b 1)
node -e "const [a,b]=process.versions.node.split('.').map(Number);if(!(a>22||a===22&&b>=12||a===20&&b>=19))process.exit(1)" || (echo Use Node 22.12 ou superior & exit /b 1)
call npm.cmd -v || exit /b 1
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
 if exist .venv (echo Ambiente incompleto. Verifique .venv & exit /b 1)
 python -m venv .venv || exit /b 1
)
"%PY%" -c "import sys;sys.exit(sys.version_info[:2] != (3,13))" || (echo Use Python 3.13 & exit /b 1)
"%PY%" -m pip install --disable-pip-version-check -r requirements.txt || exit /b 1
call npm.cmd --prefix frontend ci --no-audit --no-fund || exit /b 1
call npm.cmd --prefix frontend run build || exit /b 1
"%PY%" -c "import importlib.util,sys;sys.exit(0 if importlib.util.find_spec('PySide6') else 1)"
if not errorlevel 1 (
 "%PY%" -m pip uninstall -y PySide6 PySide6_Addons PySide6_Essentials shiboken6 || exit /b 1
)
"%PY%" -m pip check || exit /b 1
echo ASA pronto.
