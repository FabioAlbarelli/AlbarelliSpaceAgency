@echo off
setlocal
title ASA - Mission Control
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Execute Instalar.bat primeiro.
 exit /b 1
)
".venv\Scripts\python.exe" src\asa.py %*
exit /b %errorlevel%
