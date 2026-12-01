---
name: regla-cortes-los-de-premiere
description: "Los cortes de plano de un vídeo los manda la secuencia de Premiere de Anton, no la detección automática"
metadata:
  node_type: memory
  type: feedback
  originSessionId: a4f157f4-b854-469b-92ca-f2fda6613737
  modified: 2026-11-25T16:42:50.646Z
---

Para el mapa de planos y los fotogramas de un vídeo de referencia, usar los cortes de la secuencia de Premiere de Anton (leídos con el MCP premiere-pro-uxp: `get_active_sequence`, `track_type video`), no los que salgan de ffmpeg.

**Why:** V623 (25 nov 2026): la detección automática dio 22 y luego 15 planos; Anton dijo «mis cortes son los correctos» y su secuencia tenía 13.
**How to apply:** antes de `detectar_cortes.py`, leer la secuencia activa de Premiere y pasar sus inicios con `--inicios`. La detección solo sirve si Premiere no tiene secuencia. Ver [[flujo-mesa-de-prompts-anton]].
