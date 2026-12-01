---
name: regla-subtitulos-conectores
description: "Subtitulos: un conector (y, que, de, el, la, con, para, me, te, no...) va con la frase que introduce; un subtitulo no acaba en conector ni en \", y\"; no se parte \"noventa | y cinco\""
metadata:
  node_type: memory
  type: feedback
  originSessionId: ba689b54-95ea-4d8f-8e95-7307bbdb873e
  modified: 2026-11-20T20:47:50.568Z
---

Regla de Anton (20 nov 2026, V561): en los subtitulos, **el conector va con la frase**. Un subtitulo nunca termina en articulo, preposicion, conjuncion, pronombre atono (me, te, se, le...) ni "no/muy"; esas palabras pasan al subtitulo siguiente. Lo mismo con una coma: no puede quedar ", y" al final de un subtitulo con la palabra siguiente en otro (la "y" va con lo que viene). Tampoco se parte un numero ("noventa | y cinco").

**Why:** el SRT automatico (2-3 palabras por cue) dejaba cortes como "ONCE AÑOS Y | YO SEGUIA CON | LA CARA", que se leen mal y obligan a retocar cue a cue.
**How to apply:** `herramientas/premiere/subs_desde_transcripcion.py` ya lo aplica (lista CONECTORES, hasta 4 palabras si hay que arrastrar un conector). Cualquier SRT nuevo se revisa contra esta regla. Segun CLAUDE.md regla 13, el texto para `rules/video/subtitulos.md` lo propone Lino; no se edita `rules/` aqui. Relacionado: [[regla-herramientas-en-repo]].
