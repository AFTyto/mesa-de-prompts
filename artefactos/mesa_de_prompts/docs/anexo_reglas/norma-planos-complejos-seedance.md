---
name: norma-planos-complejos-seedance
description: "Norma de Anton (25 nov 2026) para planos complejos o bloqueados por moderación: Seedance 2.5 Pro (Magnific) con el frame aprobado original + refs, y voice changer de ElevenLabs; mucho más sencillo que el swap de personajes"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1bccc344-e18f-4d67-acc4-f5c60fc2cf23
  modified: 2026-11-25T11:58:27.297Z
---

Para planos complejos o que Omni bloquea por moderación, usar **Seedance 2.5 Pro por Magnific** directamente con el frame aprobado ORIGINAL (p. ej. sin camiseta) + rostros y hojas de los personajes (@Image1..N) y el prompt de acting con tiempos, frases y voces; después pasar la voz por el voice changer de ElevenLabs (cuenta de Anton) con una referencia de 15 s del personaje. Anton: «es mucho más sencillo que el swap de personajes que estoy haciendo».

**Why:** en T04 y T06 de V565 Omni bloqueó más de 14 intentos; Seedance aceptó el frame sin camiseta a la primera, con el diálogo exacto y sin palabras de más, y Anton dijo que la voz quedó bien lograda y que el acting y la calidad se veían muy bien.

**How to apply:** `herramientas/artefactos/mesa_de_prompts/generar_seedance.py` (Python; node no está instalado; clave Magnific en variable de usuario), 720p ≈ $0,55/s estimado (1080p ≈ $0,97/s), una tirada, avisar del coste. Seedance no respeta los tiempos exactos (pausas largas): recortar en montaje. Receta completa en `REGLAS_PROMPT_OMNI.md` §9. Los respaldos de frames originales están en `_mesa_local/media/res/swap_A_T##_v*.png` y como `TOMAS/APROBADAS/T##_anterior_torso.png`. Relacionado: [[regla-acting-prompt-omni-v565]], [[permiso-instalar-node]].
