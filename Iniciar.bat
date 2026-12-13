@echo off
setlocal
title ASA - Mission Control
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Execute Instalar.bat primeiro.
 exit /b 1
)
if /i "%~1"=="--cli" goto cli
if /i "%~1"=="--probe" goto cli
".venv\Scripts\python.exe" -X utf8 -m src.mission_control %*
exit /b %errorlevel%
:cli
".venv\Scripts\python.exe" -X utf8 -m src.asa %*
exit /b %errorlevel%
