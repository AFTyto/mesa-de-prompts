---
name: regla-izquierda-derecha-del-plano
description: "Izquierda y derecha SIEMPRE son las del plano (borde izquierdo de la imagen = píxel 0), nunca las del personaje; vale para prompts, checklists y análisis de tomas"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1bccc344-e18f-4d67-acc4-f5c60fc2cf23
  modified: 2026-11-28T16:34:24.288Z
---

Regla de Anton (28 nov 2026, T21 b): cuando se habla de izquierda o derecha se habla SIEMPRE DEL PLANO, nunca de los personajes. La izquierda del plano es el píxel 0 del eje x y la derecha es el píxel 1080.

**Why:** en T21 el sistema local y yo habíamos dejado la dirección de la marcha sin fijar porque no estaba medida con fiabilidad; Anton la resolvió en una frase («camina hacia la izquierda del plano»). Hablar de «la mano derecha» del personaje y de «la derecha» del cuadro a la vez genera ambigüedad.

**How to apply:** en prompts de Omni, anclajes, checklists y fichas, escribir «izquierda/derecha del cuadro (o del plano)» y decir una vez que lo son. Para las manos u otras partes del cuerpo, nombrar el lado del cuerpo («su mano derecha») solo si hace falta y sin mezclarlo con direcciones del cuadro. En las medidas de cámara: «la imagen se desliza a la derecha» = la cámara va hacia la izquierda del plano. Ver [[herramienta-mapa-acciones-tomas]] y [[regla-mirada-natural-secundarios]].
