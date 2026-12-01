---
name: color-dos-pasos-y-referencia-original
description: "El igualado de color tiene DOS pasos (cada plano a su original; luego retoque entre planos vecinos) y la referencia es el fotograma ORIGINAL, no el limpio de NB"
metadata:
  node_type: memory
  type: feedback
  originSessionId: a4f157f4-b854-469b-92ca-f2fda6613737
  modified: 2026-11-25T17:48:51.536Z
---

El color de los fotogramas generados se iguala en dos pasos: 1) cada plano con su fotograma original (`herramientas/color/igualar_color.py`), 2) un último retoque para igualar los planos entre sí (`herramientas/color/igualar_neutros.py`, con `--banda` para medir una pared y `--banda-vecinos` si el encuadre es distinto). La referencia del paso 1 es el fotograma original del vídeo (`STILLS/inicios`), no el «limpio» generado con Nano Banana.

**Why:** V623, 25 nov 2026: tras el paso 1 todo parecía bien por la métrica, pero T13 salía con la pared rosada junto a T12 (pared beige). Anton: «se igualan primero con el original y luego un último retoque entre sí»; y «el original no es rosa». Yo había dado por hecho que el rosa venía de la referencia.
**How to apply:** tras el paso 1, mirar los planos de dos en dos (sobre todo los que comparten decorado) y medir la pared y los neutros con `igualar_neutros.py`; la métrica global del paso 1 no basta para decidir. Ver [[regla-color-entre-planos]].
