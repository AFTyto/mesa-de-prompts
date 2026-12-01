---
name: permiso-instalar-node
description: Anton autoriza instalar Node.js en su PC cuando haga falta (25 nov 2026); hoy no está instalado
metadata:
  node_type: memory
  type: user
  originSessionId: 1bccc344-e18f-4d67-acc4-f5c60fc2cf23
  modified: 2026-11-25T11:40:02.489Z
---

Node.js NO está instalado en el PC de Anton (`node` no se reconoce). El 25 nov 2026 dijo: «puedes instalar node luego sin problema».

**Why:** varias herramientas del repo son `.mjs` (infra/runpod.mjs, seedance.mjs, magnific.mjs...). Para Seedance de V565 se reescribió la llamada en Python (`generar_seedance.py`) y no hizo falta.

**How to apply:** cuando una tarea necesite node de verdad, instalar la versión LTS desde la fuente oficial (p. ej. `winget install OpenJS.NodeJS.LTS`), diciéndole antes el origen y el tamaño de la descarga, y avisar al terminar. No instalar nada más sin su OK. Ver `CLAUDE.md` del repo (no improvisar instalaciones). Relacionado: [[regla-aprobados-1080-automatico]].
