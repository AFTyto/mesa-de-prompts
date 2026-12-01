@echo off
rem Mesa de prompts LOCAL (sin nube). Doble clic: arranca el servidor y abre el navegador.
cd /d "%~dp0"
python "..\..\..\herramientas\artefactos\mesa_de_prompts\servidor_local.py" --proyecto "%~dp0."
pause
