# Arranca la mesa local en segundo plano, FUERA de la terminal que lo lanza (si esa terminal se cierra, el servidor sigue vivo).
# Para cerrarlo: CERRAR_MESA.ps1. Para abrirla: http://127.0.0.1:8765  (o ABRIR_MESA.bat, que ademas abre el navegador).
$proy = (Resolve-Path $PSScriptRoot).Path
$srv  = (Resolve-Path (Join-Path $proy '..\..\..\herramientas\artefactos\mesa_de_prompts\servidor_local.py')).Path
$cmd  = "python `"$srv`" --proyecto `"$proy`" --no-abrir"
$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $cmd; CurrentDirectory = $proy }
if ($r.ReturnValue -eq 0) { Write-Host "Mesa arrancada en segundo plano (proceso $($r.ProcessId)): http://127.0.0.1:8765" } else { Write-Host "No se pudo arrancar (codigo $($r.ReturnValue))" }
