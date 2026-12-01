---
name: regla-segmentacion-subtitulos-por-sentido
description: "Reglas de corte de subtitulos por sentido (guia de Anton, 24 nov 2026): bloques indivisibles, 3-6 palabras en 9:16, 1-6 s; ficha en conocimiento/formacion/SEGMENTACION-SUBTITULOS.md"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 43ecfa6c-6eae-48d5-9749-93f7b364ab35
  modified: 2026-11-25T12:11:59.277Z
---

Anton paso una guia (`conocimiento/GUIA_SUBTITULOS.pdf`) y pidio interiorizarla antes de escribir o corregir subtitulos. Las reglas estan en `conocimiento/formacion/SEGMENTACION-SUBTITULOS.md`; leerla antes de generar cualquier SRT.

Resumen: corte por sentido, no por caracteres; cortar en pausas naturales; no separar articulo/preposicion/numero de su sustantivo (`los 30 años`, `a casa`); cada cue se entiende solo; 16:9 max 2 lineas de 35-42 caracteres; 9:16 1-2 lineas y solo 3-6 palabras; aparece con la voz y dura 1-6 s. Conjunciones y conectores van con la frase que introducen (se corta antes, no despues), de acuerdo con [[regla-subtitulos-conectores]].

**Actualización 25 nov 2026:** Anton pasó una versión en .md de la guía (`E:\Descargas\GUIA_SUBTITULOS (1).md`) con la tabla completa de «qué NO separar» (sujeto+verbo, auxiliar+verbo, sustantivo+adjetivo, adverbio, pronombre+verbo, marca+producto, cifra+unidad, «no»+verbo), el ejemplo paso a paso y la instrucción «segmenta por sentido; el texto y el orden de las palabras NO se modifican, solo los saltos de línea y los cortes de cue». Todo está ya en la ficha del repo. **Herramienta:** `herramientas/premiere/comprobar_segmentacion_srt.py <srt> [--horizontal]` (avisa de cues que acaban en artículo/preposición/conjunción/auxiliar/pronombre/número, 3-6 palabras, 1-6 s, líneas de una palabra, huecos; no toca el texto). Pasarla SIEMPRE antes de entregar un SRT. Dónde vive cada cosa: reglas en `conocimiento/formacion/SEGMENTACION-SUBTITULOS.md` (repo, área de Lino: se propone, no se commitea), comprobador en `herramientas/` (local de Anton) y este recordatorio en mi memoria.

**Why:** sus correcciones a los subs de V561 (26 cues el 24 nov 2026) eran todas de este tipo: cues que acababan en articulo/conector o partian un numero de su sustantivo.

**How to apply:** al generar o revisar subtitulos (`subs_desde_transcripcion.py`, SRT de cualquier video), pasar la lista de comprobacion de la ficha antes de entregar. Pendiente: proponer a Lino que `rules/video/subtitulos.md` enlace esta ficha (regla 13: yo no edito `rules/`).
