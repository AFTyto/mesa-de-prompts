# Plantilla de proyecto de la mesa

1. Copia esta carpeta entera a `trabajo/videos/<Vxx>/` (por ejemplo `trabajo/videos/V700/`). Los scripts de arranque usan rutas relativas (`..\..\..\herramientas\...`), asi que la profundidad importa.
2. Edita `_mesa_local/config/proyecto.json` (titulo y subtitulo que muestra la mesa) y `personajes.json` / `escenas.json` cuando los tengas. `fases.json` y `aditivos.json` ya vienen con los de V565 (editables).
3. Deja el video original en `REF/`.
4. Doble clic en `ABRIR_MESA.bat` (o `INICIAR_MESA_FONDO.ps1` para dejarla en segundo plano) -> http://127.0.0.1:8765
5. Sigue `docs/02_FLUJO_DE_TRABAJO.md` desde el paso 2 (cortes y clips).

Las carpetas vacias llevan un LEEME.txt que se puede borrar. Los datos de cada proyecto (tarjetas, medios) viven en SU `_mesa_local/`; la plantilla no contiene datos de ningun video.
