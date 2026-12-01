---
name: escalado-wan-lowram-descartado
description: Escalador "low ram" (Wan 2.1 1.3B + CausVid) probado en P011 y descartado; el Omni ampliado se ve mas realista. Anton sigue buscando otro escalador rapido
metadata:
  type: project
---

El 19 nov 2026 se probo el flujo `escalador low ram` (4xUltrasharp + refinado Wan 2.1 T2V 1.3B + CausVid, denoise 0.2) con P011: 257 s por 72 frames (bloques de 33), ~12 h para los 118 planos de 360p.

**Why:** Anton lo descarto: la cara "parece dibujada", hay errores al final del video, y el Omni ampliado (lanczos) le parece mas realista. Descartado solo este escalador, no la idea de escalar: sigue buscando uno rapido que mejore de verdad.

**How to apply:** no proponer Wan/Nomos/SeedVR2/Minimax como solucion por defecto; hasta que Anton confirme otro, los planos de 360p se quedan como salen de Omni. Script y LoRA quedan por si acaso: `herramientas/escalado/escalar_wan_lowram.py`. Relacionado: [[regla-escalado-nomos-upscale-basic]].
