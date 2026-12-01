---
name: regla-sin-lanzador-automatico
description: Anton no quiere lanzador automatico en la mesa; Claude genera las tomas a mano con generar_tomas.py
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1bccc344-e18f-4d67-acc4-f5c60fc2cf23
  modified: 2026-11-24T11:12:56.134Z
---

Sin proceso automatico vigilando la mesa. El 24 nov 2026 Anton pidio eliminar `lanzador_auto.py` ("no lo quiero en flujo"); se borraron el script, sus .ps1, config y el chip/boton de la pagina.

**Why:** vio el lanzador "abrirse" solo y no quiere procesos que lancen gasto por su cuenta.

**How to apply:** las tomas aprobadas las genera Claude a mano con `herramientas/artefactos/mesa_de_prompts/generar_tomas.py --ids V_T05,... ` (en una terminal visible, finito, 2 a la vez, tope 40 peticiones/dia, QC y registro del resultado). Anton aprueba los prompts en bloque y corrige despues lo importante. No volver a crear vigilantes ni botones de pausa. Ver [[regla-mesa-de-prompts-siempre-local]] y [[v565-no-me-esperes-despierto]].
