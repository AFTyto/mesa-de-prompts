# Cierra el servidor de la mesa (si esta) y lo vuelve a arrancar en segundo plano con el codigo actual.
& (Join-Path $PSScriptRoot 'CERRAR_MESA.ps1')
Start-Sleep -Seconds 1
& (Join-Path $PSScriptRoot 'INICIAR_MESA_FONDO.ps1')
