---
name: regla-acting-prompt-omni-v565
description: "Lecciones del piloto T67 de V565: qué escribir en el prompt de Omni para que el acting salga (acciones físicas del original, voz por segmento, sin suavizar emociones, mirada de los secundarios fijada)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1bccc344-e18f-4d67-acc4-f5c60fc2cf23
  modified: 2026-11-24T12:44:21.498Z
---

El piloto T67 (24 nov 2026) salió técnicamente limpio (QC bien) pero con el acting mal, y casi todo fue fallo de MI prompt, no de Omni.

**Why:** Anton lo corrigió así: Gerardo no se ponía de pie, no sonaba arrepentido (parecía fingido y rápido) y la amante volvía al celular. Yo había escrito «arrepentimiento calculado», «tono culpable», «sin llorar ni gritar» y no describí la voz por segmento ni el movimiento de levantarse.

**How to apply (a todas las tomas de V565 y de otros dramas):**
1. Antes de escribir la interpretación, mira los fotogramas del original en orden y anota las ACCIONES FÍSICAS (se levanta, se sienta, camina, se gira): si no están en el prompt, Omni no las hace.
2. No suavices la emoción que quiere Anton: nada de «calculado», «contenido», «sin llorar» salvo que él lo pida. Escribe señales físicas (voz quebrada, ojos húmedos, respiración entrecortada, cejas con extremo interior arriba) y NO gestos.
3. Escribe la interpretación vocal POR SEGMENTO (volumen, ritmo, pausas, quiebre, respiración); sin eso la voz sale neutra y rápida. Da tiempo a las frases emocionales (≥ 3,5 s) y pide terminar antes de los últimos segundos; sube la duración (T67: 12 s) si hace falta.
4. Fija la mirada y el estado de los personajes secundarios en CADA segmento (Daniela derivó al celular); estado final en positivo, no prohibiciones.
5. Los cambios de Anton sobre una generación se aplican a TODOS los prompts de la fase (regla del GATE 4), y el diagnóstico (prompt vs Omni) se le dice con honestidad antes de gastar.
6. **Regla consolidada (24 nov 2026, mejora enorme de prompting según Anton):** `herramientas/artefactos/mesa_de_prompts/REGLAS_PROMPT_OMNI.md` (local, no se commitea). Es LA referencia para promptear Omni para Anton. **Cada corrección suya que aporte información de mejora se añade a su «Registro de correcciones»** además de aplicarse a la toma. Claves nuevas: frase compartida completa en ambas tomas; duración = habla + margen corto y cierre de audio explícito (si no, Omni alucina voz al final); mesero/objetos que desaparecen se resuelven diciendo adónde van; «sin subtítulos» también en el resumen y voz idéntica de principio a fin.
Ver [[v565-no-me-esperes-despierto]], [[flujo-mesa-de-prompts-anton]] y [[regla-frases-compartidas-y-miradas-v565]].
