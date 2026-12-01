---
name: regla-color-entre-planos
description: Paso fijo de todos los videos IA Drama: al terminar las imagenes de escenas, igualar el color entre planos y cada plano con su fotograma original, con herramientas/color/igualar_color.py
metadata:
  type: feedback
---

Regla de Anton (18 nov 2026): **en todos los vídeos**, cuando están terminadas todas las imágenes de escenas, se iguala el color entre
planos (curva única por escena) y cada plano recibe arreglos de color similares a los de su fotograma del original. Para V561 se usan
todas las herramientas de color creadas en V462; se podrán mejorar con el paso de los vídeos.

**Why:** que las escenas se vean coherentes y con el mismo acabado que la referencia que se clona.
**How to apply:** tras las imágenes, `herramientas/color/escenas_desde_mapa.py` + `herramientas/color/igualar_color.py` (generadas con los
mismos nombres que `REFERENCIA/frames/`, piel protegida porque el reparto cambia de etnia). Revisar la hoja `--hoja`. Mejorar la herramienta
cuando se vea un fallo. Pendientes de generalizar: colores de objeto (vestido, perlas), desposterizado, color del paquete (ver `_archivo/V462/color/`).
Ver [[regla-herramientas-en-repo]].

**Estado 18 nov (versión 2, medida en V462):** transporte 3D + residuo 1,0 siempre + piel protegida: error de salto entre planos 3,86 -> 1,81 (peor 15,2 -> 7,31), paleta 6,34 -> 5,26. Exporta LUT .cube por plano/escena (ffmpeg lut3d la reproduce con 0,5/255 de diferencia) para clips de vídeo y Premiere. Nitidez como pista de profundidad: mejora de 0,08, descartada. Medir siempre con `herramientas/color/medir_color.py`.

