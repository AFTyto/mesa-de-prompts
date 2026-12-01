---
name: regla-aprobados-1080-automatico
description: "V565 - un clip aprobado en la mesa (o subido desde Flow) se escala y copia solo a APROBADOS_1080/<Vxx>_T##.mp4 con el nombre de la secuencia"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1bccc344-e18f-4d67-acc4-f5c60fc2cf23
  modified: 2026-11-24T14:36:42.387Z
---

Al aprobar un clip en la mesa (o subir uno de Flow, que entra aprobado), el servidor de la mesa lo copia solo a `trabajo/videos/<Vxx>/APROBADOS_1080/<Vxx>_T##.mp4` (V565_T01.mp4; la unión T44+T45 = V565_T44.mp4). API 360p se escala antes con «upscale basic» (ComfyUI); ≥1080 (Flow, paquetes) se copia sin reescalar. Si cambia la versión aprobada se actualiza; el archivo viejo va a `_retirados/`, nunca se borra.

**Why:** Anton pidió el 24 nov 2026 que el nombre siguiera la secuencia y que no hubiera que mover nada a mano. Es una acción del servidor al guardar la tarjeta, NO un lanzador ni proceso vigilante (ver [[regla-sin-lanzador-automatico]]).

**How to apply:** código en `herramientas/artefactos/mesa_de_prompts/aprobados.py` (`--todo` revisa todo; se llama desde `servidor_local.py`). Si ComfyUI está cerrado, la tarjeta avisa («Clip aprobado · falta pasarlo a 1080 aprobados») y se completa con `aprobados.py --todo`. En V565 ya están los 61 aprobados.
