---
name: regla-no-reescalar-paquetes-1080
description: IA Drama - los planos de paquete ya se generan a 1080 y NO se reescalan; solo se reescalan los clips de 360p
metadata:
  node_type: memory
  type: feedback
  originSessionId: 071bfcbf-813f-4e1d-9977-936cf2ff989f
  modified: 2026-11-19T15:09:55.741Z
---

Solo se reescalan (ComfyUI, flujo "upscale basic") los clips generados a 360p. Los planos con paquete se generan a 1080p y no pasan por escalado.

**Why:** al reescalar un plano con paquete se pierde mucha informacion (texto del empaque).

**How to apply:** en pruebas y en el escalado final, excluir los planos de paquete (en V561: P082, P084-P087, P134A/B, P135A/B, P136 y los hechos a mano en Flow a 1080). Probar modelos de escalado con clips de 360p (caras, objetos), nunca con los de 1080. Relacionado: [[regla-herramientas-en-repo]].
