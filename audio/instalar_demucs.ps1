# Instala demucs (separador de voz/musica) en un entorno aparte: trabajo/_tools/venv_demucs. No toca el Python del sistema ni el de ComfyUI.
# uso (desde la raiz del repo): powershell -File herramientas/audio/instalar_demucs.ps1
# Deja el registro en trabajo/_tools/venv_demucs_install.log. Luego: trabajo/_tools/venv_demucs/Scripts/python.exe herramientas/audio/separar_musica.py <video> <salida>
$ErrorActionPreference = "Continue"
$raiz = (Get-Location).Path
$venv = Join-Path $raiz "trabajo\_tools\venv_demucs"
$log = Join-Path $raiz "trabajo\_tools\venv_demucs_install.log"
New-Item -ItemType Directory -Force (Join-Path $raiz "trabajo\_tools") | Out-Null
"inicio $(Get-Date)" | Out-File $log -Encoding utf8
python -m venv $venv *>> $log
& "$venv\Scripts\python.exe" -m pip install --upgrade pip *>> $log
& "$venv\Scripts\python.exe" -m pip install demucs librosa soundfile *>> $log
& "$venv\Scripts\python.exe" -c "import torch, demucs, librosa, soundfile; print('IMPORT_OK torch', torch.__version__, 'cuda', torch.cuda.is_available())" *>> $log
"fin $(Get-Date)" | Out-File $log -Append -Encoding utf8
