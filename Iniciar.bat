@echo off
setlocal
title ASA - Mission Control
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
 echo Execute Instalar.bat primeiro.
 exit /b 1
)
".venv\Scripts\python.exe" -X utf8 -m src.launch %*
exit /b %errorlevel%
