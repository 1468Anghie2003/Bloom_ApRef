@echo off
chcp 65001 >nul
title Instalar Bloom
cd /d "%~dp0"
echo.
echo   Instalando Bloom. Esto se hace una sola vez y necesita internet.
echo.
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% --version || (echo No encontre Python. Instala Python 3 desde python.org y marca "Add to PATH". & pause & exit /b 1)
if not exist .venv (
  echo Creando entorno virtual...
  %PY% -m venv .venv || (echo No se pudo crear el entorno. & pause & exit /b 1)
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt || (echo Fallo la instalacion de paquetes. & pause & exit /b 1)
if exist resultados.zip if not exist salidas\fase_12\manifest.json (
  echo Descomprimiendo modelos e imagenes del pipeline...
  tar -xf resultados.zip && del resultados.zip
)
if not exist modelos\coach\q_coach_final.npz (
  echo No hay modelos entrenados. Se ejecuta el pipeline completo, tarda unos 15 minutos.
  cd pipeline
  python ejecutar_todo.py
  cd ..
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0crear_accesos.ps1"
echo.
echo   Listo. Bloom se abrira ahora y cada vez que enciendas la laptop.
echo   Acceso directo en el escritorio: Bloom
echo.
start "" wscript.exe "%~dp0abrir_bloom.vbs"
pause
