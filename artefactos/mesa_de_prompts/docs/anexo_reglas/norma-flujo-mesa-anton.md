---
name: norma-flujo-mesa-anton
description: "Norma final de la mesa de prompts (25 nov 2026): local, sin topes (solo informar gasto total), una tirada, tomas extra -ext1, aprobados 1080, subs según original, música la pone Anton, nada se commitea"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1bccc344-e18f-4d67-acc4-f5c60fc2cf23
  modified: 2026-11-25T12:25:07.370Z
---

Norma completa en `herramientas/artefactos/mesa_de_prompts/FLUJO_MESA.md` (local; junto a `REGLAS_PROMPT_OMNI.md` y `LEEME.md`). Respuestas de Anton al cerrar V565:
- Es **solo suya y local**; **nada se commitea nunca**; lo útil para el equipo se propone a Lino aparte.
- **Orden de fases no fijo**: manda el orden del proyecto (si hace falta b-roll antes que escenas, se hace).
- **Motores** (lista aprobada): NB 2.1 imágenes; Omni 360p + Nomos por defecto; Seedance 2.5 (Magnific) para complejos/bloqueados + voice changer; Flow para producto; caso extremo flujo local ComfyUI.
- **Sin topes**: solo informar del gasto TOTAL en la cabecera de la mesa.
- **Una tirada por toma**, con reintento solo si Omni bloquea.
- **Voces de referencia**: no hay que guardarlas ni catalogarlas, pero tampoco borrarlas.
- **Tomas extra**: se nombran `T08-ext1`, `T09-ext1`… (nunca tras la última toma); un clip puede servir a varias (`titulo_alias`).
- **Entrega**: `APROBADOS_1080/` basta (no Drive ni Premiere salvo que lo pida).
- **Subtítulos**: estilo en base al del vídeo original + guía de segmentación + `comprobar_segmentacion_srt.py`. **Música y sonido** los pone él; si lo pide, separar la música del original (`separar_musica.py`).
- **Informe de costes**: siempre con la plantilla de [[regla-resumen-de-costo]].

**Why:** Anton cerró V565 el 25 nov 2026 (67 tomas aprobadas en `APROBADOS_1080/`) y pidió dejar la mesa como regla.

**How to apply:** leer `FLUJO_MESA.md` al empezar cualquier drama con la mesa. Relacionado: [[regla-mesa-de-prompts-siempre-local]], [[regla-sin-lanzador-automatico]], [[regla-aprobados-1080-automatico]], [[norma-planos-complejos-seedance]], [[regla-acting-prompt-omni-v565]].
