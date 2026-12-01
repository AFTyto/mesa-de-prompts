---
name: regla-subtitulos-minusculas
description: "Subtítulos SIEMPRE en minúsculas normales (mayúscula solo tras punto/oración o párrafo nuevo y nombres propios), nunca todo en MAYÚSCULAS"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 98f633a3-011c-4c7f-a5fe-8d0a9bc8d348
  modified: 2026-11-25T13:59:48.315Z
---

Regla de Anton (25 nov 2026, V606): los SRT que genero van **siempre en minúsculas normales**: primera letra en mayúscula solo al empezar oración (tras punto, `?`, `!`) o párrafo nuevo, y en nombres propios (Selvia). Nunca todo en MAYÚSCULAS.

**Why:** en Premiere él pasa a mayúsculas con un botón, pero el camino contrario no existe: si el SRT viene en mayúsculas hay que rehacer todo. (Yo había entregado V606 en mayúsculas porque `subs_por_sentido.py` hacía `.upper()` y V561 salía así.)
**How to apply:** `herramientas/premiere/subs_por_sentido.py` ya no pone `.upper()` en los cues automáticos y los grupos de `esperado` se escriben en minúsculas (el segundo cue de una frase partida empieza en minúscula). Al revisar un SRT antes de importarlo: ningún cue en mayúsculas. Complementa [[regla-subtitulos-conectores]] y `conocimiento/formacion/SEGMENTACION-SUBTITULOS.md`; según la regla 13 del repo, el texto para `rules/video/subtitulos.md` se le propone a Lino.
