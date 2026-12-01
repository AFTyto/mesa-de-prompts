---
name: regla-nunca-fiarse-transcripcion-premiere
description: "Subtitulos: la transcripcion de Premiere nunca es fuente de verdad del texto; antes de generar el SRT comparar palabra por palabra con el guion y no entregar con palabras que falten"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 3c5d8bd0-33f3-4eb5-a5f9-12fae3dd696a
  modified: 2026-11-27T13:38:24.948Z
---

Regla de Anton (27 nov 2026, V639): **nunca confiar en la transcripción de Premiere** para el texto de los subtítulos. Premiere se come palabras (conectores, "Por", "Durante", "llévate Selvia"), oye mal los nombres (Selvia salía "Elvia" y "selva") y mezcla frases.

**Why:** en V639 generé el SRT directamente desde `01_INSUMOS/V639_Reference.json` y entregué sin comparar con el guion; faltaban 13 palabras (12 huecos) y Anton lo detectó. Yo había dado por buena la transcripción y solo había mirado "por encima" cuatro diferencias.

**How to apply:**
1. Antes de generar o importar cualquier SRT, compara el texto con el guion de la pieza (`Guion - Vxxx` en `00_BRIEF`) palabra por palabra (difflib sobre tokens normalizados, cifras a palabras) y saca la lista de palabras que faltan y que sobran.
2. El guion manda para el texto; la transcripción solo da los tiempos. Las palabras que faltan se insertan en su cue (el script ya sabe interpolar tiempos de palabras que el audio no trae) y se avisa a Anton de cuáles fueron.
3. Si el audio dice algo distinto del guion (la VO cambió), no decidir: preguntar.
4. Esto corrige la frase vieja de `subs_por_sentido.py` "los subtítulos siguen al audio, no al guion": el audio solo manda si Anton lo confirma.
5. No entregar sin pasar además la segmentación (`comprobar_segmentacion_srt.py`) y decir los avisos que se dejan a propósito.

Relacionado: [[regla-segmentacion-subtitulos-por-sentido]], [[regla-subtitulos-conectores]], [[regla-subtitulos-minusculas]].
