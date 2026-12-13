@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 if exist ".venv" (
  echo Ambiente incompleto. Verifique .venv.
  exit /b 1
 )
 python -m venv .venv || exit /b 1
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install --disable-pip-version-check -r requirements.txt || exit /b 1
"%PY%" -m pip check || exit /b 1
"%PY%" -c "import krpc, PySide6; print(PySide6.__version__); from importlib.metadata import version; print('kRPC', version('krpc'))"
