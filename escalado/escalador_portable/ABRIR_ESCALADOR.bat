@echo off
rem Abre la pagina del escalador (sube un video 360p/720p y lo lleva a 1080). La primera vez prepara su entorno (internet, 1-3 min).
cd /d "%~dp0"
where python >nul 2>nul || (echo Falta Python 3.9+ . Instalalo desde python.org y vuelve a abrir esto. & pause & exit /b 1)
python servidor_escalador.py
pause
