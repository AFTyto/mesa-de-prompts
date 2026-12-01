---
name: flujo-mesa-de-prompts-anton
description: "Flujo propio de Anton (V565 en adelante): artefacto \"Mesa de prompts\" para aprobar cada prompt y luego cada resultado, solo en su entorno, nunca en git; NB 2.1 siempre"
metadata:
  node_type: memory
  type: feedback
  validado: "21 nov 2026 por Anton en retratos, hojas y voces (funcionó, sin mejoras); reglas completas en herramientas/artefactos/mesa_de_prompts/LEEME.md (local, no git)"
  originSessionId: 5a53205f-5b47-486f-9afb-0d33148f4057
  modified: 2026-11-23T15:39:19.935Z
---

**ACTUALIZACIÓN 24 nov 2026: la mesa ya no es un artefacto de claude.ai sino una página local con servidor propio; ver [[regla-mesa-de-prompts-siempre-local]]. Lo de abajo sobre `Artifact`/`ArtifactData`/`db` está superado.**

Anton (no es Lino) trabaja el drama con un flujo propio que mejora el de la skill `drama-ad-machine` sin modificarla: en cada fase se publica un artefacto (**Mesa de prompts**, `herramientas/artefactos/mesa_de_prompts/index.html`, base de datos `db`) donde ve el original a clonar a la izquierda y el prompt en español a la derecha, y puede editarlo, añadir consideraciones y activar aditivos. Orden: **aprueba el prompt, luego se genera, luego aprueba el resultado** (imágenes y también vídeo: primero prompt, luego imagen/clip).

**Imágenes: siempre Nano Banana 2.1** (API Gemini), nunca Pro/Magnific, salvo orden suya.

**Why:** el 21 nov 2026 pidió ver y controlar cada prompt antes de gastar; quiere que los aditivos/sugerencias le den a Claude más contexto de lo que él espera del resultado.

**How to apply:**
- Todo esto es local de Anton: vive en `herramientas/` (excluida de git en `.git/info/exclude`). Nunca commitear ni tocar `herramientas/README.md` por esto.
- Al cerrar cada fase o gate, preguntarle si el artefacto/sistema funcionó y le gustó. Solo si dice que sí y sin mejoras se guarda como regla y se organiza en `herramientas/`.
- Ejecución: recomendado aprobar todos los prompts de la fase y lanzar en un lote cuando diga «lanza»; las repeticiones solo de lo marcado ✗. No puedo reaccionar a cada aprobación sin estar activo: leo la base con ArtifactData al pedirlo.
- **Ajuste vs persona nueva (21 nov):** un ajuste sobre una imagen ya generada ("un poco más inflamada") se hace como retoque con ESA imagen como referencia; solo si hay que cambiar a la persona se cambia el prompt y se genera desde cero. Cada versión nueva se añade al lado de las anteriores (v1, v2...) con su origen ("desde el prompt" / "retoque de vN") y el prompt enviado.
- Lo que se envía a Nano Banana es el prompt aprobado más los aditivos activos; las notas internas de Claude no van en «consideraciones».
- Pantalla grande en cada imagen/vídeo y sin recomprimir: ver [[regla-artefactos-pantalla-completa]].
