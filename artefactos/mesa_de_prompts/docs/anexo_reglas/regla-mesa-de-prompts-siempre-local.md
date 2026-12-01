---
name: regla-mesa-de-prompts-siempre-local
description: "La Mesa de prompts de Anton es un HTML con servidor LOCAL (http://127.0.0.1:8765), nunca un artefacto de claude.ai; dónde vive y cómo se escribe en ella"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1bccc344-e18f-4d67-acc4-f5c60fc2cf23
  modified: 2026-11-23T19:30:27.865Z
---

Anton (24 nov 2026, V565): "el artefacto en local, no hay discusión en eso". La mesa de prompts **no** se publica como artefacto de claude.ai: ese tiene tope de 256 MiB por versión (se llenó con ~110 PNG de 2 MB) y no admite vídeo en HD, que necesita para las animaciones. Se lo dijo al empezar el flujo y yo lo entendí mal como "no a git".

**Why:** necesita servir imágenes sin recomprimir y vídeos HD de las animaciones; la nube no los aguanta. [[flujo-mesa-de-prompts-anton]]

**How to apply:**
- Arrancar con `trabajo/videos/<Vxx>/ABRIR_MESA.bat` (servidor `herramientas/artefactos/mesa_de_prompts/servidor_local.py`, página `index_local.html`, puerto 8765; sirve Range para vídeo).
- Datos en `<proyecto>/_mesa_local/items/*.json` y `config/*.json`; medios en `_mesa_local/media/` o rutas relativas al proyecto (`TOMAS/B/..`). Las rutas de `resultados[].path` pueden apuntar a `TOMAS/...` directamente (PNG/MP4 original completo).
- Claude escribe en la mesa editando esos .json (utilidad `mesa_local.py add|set|ver|estados`; la página se refresca sola) y lanza con `construir_jobs.py --mesa _mesa_local`. Nada de `Artifact`/`ArtifactData` para la mesa. Antes de editar un item, leerlo de nuevo: Anton guarda cambios desde la página.
- **Servidor vivo:** si lo lanzo en una pestaña del terminal del panel, se muere al cerrar esa pestaña (ni `Start-Process -WindowStyle Hidden` lo salva; pasó el 24 nov y Anton lo vio caído). Siempre arrancarlo con `trabajo/videos/<Vxx>/INICIAR_MESA_FONDO.ps1` (proceso creado vía WMI, fuera de la terminal) y comprobar `/api/state`. Cerrar con `CERRAR_MESA.ps1`. Anton puede usar `ABRIR_MESA.bat`.
- **Lanzador automático de vídeo (24 nov 2026, flujo de Anton):** Anton aprueba los prompts de la fase 8 de uno en uno en la mesa; `lanzador_auto.py` (en segundo plano: `INICIAR_LANZADOR_FONDO.ps1`, parar con `CERRAR_LANZADOR.ps1`, pausa desde el botón de la cabecera) genera solo las tarjetas en «aprobado» con ruta api360 y prompt nuevo (huella distinta de `lanzado`), pasa `qc.py` y registra el clip como resultado. Topes en `_mesa_local/config/lanzador.json` (40 peticiones/día, 15 USD/día, concurrencia 2), sin reintentos automáticos (error con botón Reintentar). Si Anton pone una tarjeta en «corregir» me avisa y reviso su nota; si una ya generada necesita cambio, me avisa y hago versión nueva (aprobarla genera otra). Sin A/B: una tirada por toma. **Incidente 24 nov:** la primera versión relanzó T67 por un fallo de lista obsoleta en la «adopción»; paré el proceso a los ~60 s (posible gasto ≤ $0,33, sin clip registrado); corregido y probado con `--ensayo`. Antes de armar cualquier automatización que gaste: ensayo en seco.
- El artefacto viejo de la nube (https://claude.ai/artifact/9KPS7c6p1fdirhQ11fvvRy) queda obsoleto; no borrarlo sin que lo pida.
- Reemplaza el criterio de [[regla-artefactos-pantalla-completa]] sobre el límite de 15 MB: en local no hay tope; vídeos originales sin recodificar.
