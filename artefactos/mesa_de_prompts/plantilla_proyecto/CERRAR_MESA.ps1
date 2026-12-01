# Cierra cualquier servidor de la mesa local que siga escuchando en el puerto 8765 (para reiniciarlo con codigo nuevo).
$ids = Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique
foreach ($id in $ids) {
  $cmd = (Get-CimInstance Win32_Process -Filter "ProcessId=$id").CommandLine
  if ($cmd -like '*servidor_local.py*') { Stop-Process -Id $id -Force; Write-Host "Cerrado el servidor $id" } else { Write-Host "El proceso $id no es la mesa: no se toca ($cmd)" }
}
if (-not $ids) { Write-Host "No habia ningun servidor en el puerto 8765" }
