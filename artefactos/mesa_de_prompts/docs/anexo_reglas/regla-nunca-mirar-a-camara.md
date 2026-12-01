---
name: regla-nunca-mirar-a-camara
description: Mirada en IA Drama: no mira a cámara salvo etiqueta (a cámara) o excepción narrativa de Lino; "casi a cámara" no es cámara; Nano Banana gira demasiado los ojos si se piden grados; plan de pruebas y fallback Flux/Klein
metadata:
  node_type: memory
  type: feedback
  originSessionId: 2f5979a9-e3fe-4e01-96fe-ef475d91de95
  modified: 2026-11-18T13:41:43.738Z
---

Regla de Lino (12 nov 2026, V462; reafirmada 18 nov en V561): ningún personaje mira al objetivo salvo que se indique. Mirar a cámara rompe la narrativa de la actuación.

**Matices de Lino (V561, 18 nov):**
- "Casi a cámara" NO es mirar a cámara: hay un margen mínimo entre pupila directa al lente y no, y es claramente perceptible. Los agentes que fichan los planos tienden a marcar como "a cámara" miradas que no lo son: hay que medir, no suponer.
- Excepciones narrativas SÍ a cámara: líneas con etiqueta (a cámara) del guion; el lente es un objeto del mundo (el móvil de quien fotografía); posar para una foto sin móvil en medio; un plano de voz en off con espejo que "rompe la cuarta pared"; un personaje que habla directo a otro con la cámara en su lugar si Lino lo valida.
- Si el original mira a cámara sin etiqueta, NO decidir: preguntar plano a plano.
- Si un objeto está entre cámara y personaje (móvil), mira el objeto, no la cámara.

**Técnica:** Nano Banana, si se le piden "unos grados hacia X", gira muchísimo los ojos. Hay que ser muy cuidadoso al mencionar "cámara" o "mirada". Lino prueba prompts a mano (18 nov). Si no sale bien: generar con Nano Banana y dirigir la mirada en local con Flux 2 Klein (mucho más sensible a la dirección de escena). Anteriores: la cara puede apuntar a cámara con los ojos desviados; el retrato frontal arrastra la mirada a cámara (decir "IGNORE the gaze of the character images").

**Why:** mirar a cámara pierde la narrativa; Lino lo prioriza sobre el clon 1:1 de la mirada, pero respeta la dirección y emoción del original.
**How to apply:** en la ficha de cada plano anotar dirección y decisión; revisar ojos ampliados; ver [[ia-drama-v462-escenarios-y-magnific]] y [[klein-correccion-texto-empaque]].
