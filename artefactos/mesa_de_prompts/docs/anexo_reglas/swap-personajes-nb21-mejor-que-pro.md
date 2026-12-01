---
name: swap-personajes-nb21-mejor-que-pro
description: V561: para cambiar personajes del fotograma original por los nuestros, Nano Banana 2.1 (API Gemini) integra mucho mejor que NB Pro (Magnific); el prompt corto de Anton
metadata:
  type: feedback
---

Para el swap de personajes sobre el fotograma original (calco), usar **Nano Banana 2.1 por API Gemini** (`gemini_run.py`, kind image, 2K 9:16), no Nano Banana Pro de Magnific. Prompt de Anton, tal cual: "Replace the character in the scene with the female character shown in mari_sheet_hinchada_v8.png. Keep the set and environment identical to those of the original image, integrating the character perfectly into the scene." Refs: fotograma original + hoja del personaje (1 frontal si no hay hoja).

**Why:** el 19 nov 2026 Anton probó 2.1 y salió "muchisimo mejor, usable"; NB Pro daba un "sticker" (cara con otra luz y nitidez, manos del tono original) que ni prompts largos ni post-proceso local (`herramientas/imagen/integrar_cara.py`) arreglaron. Prompts largos con geometria/luz detallada empeoran: el corto integra mejor.
**How to apply:** el fotograma de referencia ya es 9:16, no hace falta paso B de extension. La clave de Magnific esta en la variable de usuario de Windows, no en `.env`; la de Gemini si esta en `.env` y ya acepta pagos. Ver [[mari-v561-aspecto-y-hojas]].
