---
name: regla-escalado-nomos-upscale-basic
description: El escalado 360->1080 se hace con el flujo local "upscale basic" (2xNomosUni + lanczos); V462 uso ese, no SeedVR2. SeedVR2 y Minimax H3 descartados por lentos
metadata:
  type: feedback
---

El escalado de clips de 360p a 1080p se hace con el flujo local de ComfyUI **"upscale basic"**: `VHS_LoadVideoPath` -> `ImageUpscaleWithModelBatched` (2xNomosUni_span_multijpg_ldl, float32, per_batch 12 en 360p; per_batch 2 en 720p) -> `ImageScaleBy` lanczos (factor 1080/(2*ancho)) -> `SaveVideoWithPath` a 24 fps con el audio. Es lo que se uso en V462 (confirmado por Anton con las notas de esa sesion), no SeedVR2 ni Minimax H3.

**Why:** Anton creyo recordar que V462 se escalo con SeedVR2 7B y luego con Minimax H3; las pruebas de ambos tardaron ~12 min por clip de 3 s (SeedVR2 3B 740 s, 7B 717 s) y se descartaron. Remacri dio un resultado muy malo. Nomos es rapido (14-27 s por clip) y fue lo realmente usado.

**How to apply:** `herramientas/escalado/escalar_finales.py` (usa `escalar_comfy.py` con Nomos). Los planos que ya son 1080 (paquetes, Flow) se copian sin escalar. Los planos de caras muy pequenas (plano general) no se salvan escalando: se regeneran en 1080 con Omni. Trampas de V462: sin pista de audio VHS falla; clips no 9:16 exacto hay que recortar a 1080x1920. Relacionado: [[regla-no-reescalar-paquetes-1080]].

**ESTANDAR desde el 28 nov 2026 (decidido por Anton tras comparar 360p / Comfy / script en V565 T08 v2: "se ve PERFECTO"):** el boton Aprobado de la mesa escala con el **escalador portable** (`herramientas/escalado/escalador_portable/escalar.py`): receta de `upscale basic` = 65 % Nomos + 35 % lanczos + grano, ONNX con DirectML/CPU, sin ComfyUI y valido en AMD. ComfyUI solo con `MESA_ESCALADOR=comfy`. Pendiente: probarlo en la PC con AMD con un clip real.
