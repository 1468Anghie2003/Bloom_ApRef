@echo off
chcp 65001 >nul
cd /d "%~dp0pipeline"
set PY=..\.venv\Scripts\python.exe
if not exist %PY% set PY=python
echo Corrida completa, unos 15 minutos. Para una prueba corta usa: ejecutar_pipeline.bat --rapido
%PY% ejecutar_todo.py %*
pause
