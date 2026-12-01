---
name: regla-herramientas-en-repo
description: Regla general de Anton: toda herramienta Python propia (cualquier sesión) se guarda en herramientas/<área>/ del repo creative, con rutas relativas al proyecto, y se registra en herramientas/README.md
metadata:
  type: feedback
---

El usuario es Anton. El 18 nov 2026 pidió ordenar todas las herramientas Python creadas en esta sesión y en la de V462 en una carpeta especial del repo, y dejar como regla general suya que **todas las herramientas propias se guarden ahí**, para reutilizarlas al afinar herramientas locales.

**Why:** `trabajo/` está fuera de git y las herramientas se perdían o quedaban con rutas fijas de un vídeo (V462 tiene 136 scripts, la mayoría de un solo lote).
**How to apply:** crear cada herramienta nueva en `herramientas/<área>/` (áreas actuales: mirada, referencia, mapa-planos; ayudas en `_comun/pbb.py`: `PROY`, `salida(area)`, `tc`, `sec`), sin rutas fijas (se lanza con `cd trabajo/videos/Vxx`), con docstring de uso y una línea en `herramientas/README.md`. Scripts de un solo lote: `herramientas/_archivo/<proyecto>/`. Descartados: `_archivo/` con el motivo en el nombre. Quedó también en `C:\Users\aft-a\.claude\CLAUDE.md` (sección "Reglas de Anton"). **Es solo local de Anton: no hacer commit ni proponerla a Lino (Anton no toca esa área; `herramientas/` está en `.git/info/exclude`).** Ver [[zimage-mirada-receta]].

**Actualización v0.1.0 (1 dic 2026):** `herramientas/` ya es un repo de git propio (la mesa y sus herramientas), distinto del repo `creative`; se actualiza con `python herramientas/mesa.py actualizar`. Lo del `.git/info/exclude` sigue valiendo para `creative`.
