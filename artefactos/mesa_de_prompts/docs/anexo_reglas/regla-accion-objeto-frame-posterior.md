---
name: regla-accion-objeto-frame-posterior
description: "Si Omni no logra una acción con objeto (dejar una pesa), cambiar el frame inicial al estado posterior a la acción y quitar la acción del prompt; validado en T21 de V565"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1bccc344-e18f-4d67-acc4-f5c60fc2cf23
  modified: 2026-11-24T13:26:06.251Z
---

Cuando una acción de manipular un objeto falla en Omni (soltar, dejar, colocar), no se insiste con más texto: se cambia el frame inicial al estado POSTERIOR (objeto ya colocado, mano recién soltada) mediante un retoque de un solo cambio con NB 2.1 sobre el frame aprobado, y el prompt no pide ninguna acción con el objeto («ya está colocado desde el primer fotograma, nadie lo toca»).

**Why:** en T21 de V565 la pesa desaparecía en el aire (v1) y seguía fallando (v2) pese a darle un hueco concreto; con este método salió perfecta a la primera (v3, aprobada por Anton el 24 nov 2026).

**How to apply:** receta completa en `herramientas/artefactos/mesa_de_prompts/REGLAS_PROMPT_OMNI.md` §5b (local). Guardar el frame anterior como `T##_anterior_<motivo>.png`. Añadir futuras variantes de esta receta a ese registro. Ver [[regla-acting-prompt-omni-v565]].
