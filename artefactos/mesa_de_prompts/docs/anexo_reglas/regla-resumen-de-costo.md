---
name: regla-resumen-de-costo
description: "Formato fijo cuando Anton pide un resumen de costo de un video: titulo con total aproximado y lista por rubro (imagenes, clips API, creditos, local $0)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: ba689b54-95ea-4d8f-8e95-7307bbdb873e
  modified: 2026-11-21T13:59:46.118Z
---

Cuando Anton pida un "resumen de costo" de un video, usar siempre este formato (modelo que dio con V560):

- Titulo en negrita: `Coste de V<n>: ≈ $<total> (estimado, a tarifa publicada)`.
- Lista de viñetas, sin tabla, un rubro por viñeta:
  - Imagenes: ≈ $ (cantidad y tarifa; avisar si es un techo).
  - Clips por API: ≈ $, desglosado en material que quedo / primera pasada y correcciones, versiones descartadas y pruebas (separar 360p y 1080p si aplica).
  - Otros generadores (Seedance/Magnific, Flow a mano): decir si ya van dentro de los clips o si no se pudieron medir, y que el dato real esta en el saldo del servicio.
  - Voces y SFX / STT (ElevenLabs): creditos del plan, no dolares; no se suman.
  - Subtitulos, renders, comparativas y escalado local: $0, son locales.
- Cerrar con una linea de donde esta el dato real (saldo o gasto en AI Studio / Magnific) y, si hay un dato util, una sola observacion (p. ej. que habria costado 360p + escalado local).

**Why:** Anton lo pidio el 21 nov 2026 tras ver mi primer resumen de V561 en parrafos largos; el suyo es corto, por rubros, con cifras aproximadas y lo no medible dicho en una frase.

**How to apply:** tarifas en `.claude/skills/drama-ad-machine/SKILL.md` (Omni 360p ~0,023 / 720p ~0,07 / 1080p ~0,104 USD por s) y `references/calco-referencia.md` (Nano Banana 2.1: 1K ~0,034, 2K ~0,05 por imagen). Fuentes de cantidades: `TOMAS/lanzar_stdout.txt`, `TOMAS/log_correcciones.txt`, `VOICE/VO_OMNI/log.txt` y los `jobs_*.json`. No inventar precios que no esten en el repo. Ver [[v462-generacion-omni-por-api]].
