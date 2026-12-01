# Cambios

## 0.1.2 - ahorro de tokens
- Nuevo `armar_prompt.py`: expande un spec mínimo de toma (`_mesa_local/specs/T##.json`) con la biblioteca del proyecto (`_mesa_local/biblioteca/personajes.json`, `lugares.json`) y los bloques globales (`formulas/bloques.json`) al prompt completo; `--escribir` lo guarda en `prompt_final` sin pisar ediciones del director. Piloto: ~25-30 % del prompt es estable.
- Nuevo `intentos.py` y bloque plegable «Intentos de esta toma» en la mesa: registro compacto de intentos (qué cambió, qué dijo el director, qué falló) y diagnóstico anotado en la tarjeta; detecta reintentos idénticos.
- Nuevo `ver_toma.py` (una toma en ~600 tokens en vez de abrir la tarjeta entera) y `resumen_planos.py` (una línea por toma, guardada en `_mesa_local/RESUMEN_PLANOS.md`).
- Los clips de Flow de 720p se escalan a 1080 al subirlos (ya lo hacía; el texto del panel lo aclara) y quedan en `APROBADOS_1080/<Vxx>_T##.mov`.
- Versión instalada visible en la esquina de la mesa.
- Plantilla de proyecto con `biblioteca/` y `specs/` vacías.
- `CLAUDE_MESA.md`: leer el resumen de planos una vez, usar `ver_toma.py` en vez de abrir tarjetas, `intentos.py` antes de reintentar.
- `PLAN_AHORRO_TOKENS.md`: plan de ahorro (biblioteca de fórmulas, fichas de imagen por subagente, resúmenes, catálogo de scripts, repeticiones, hallazgos de la comunidad).

## 0.1.1
- Tarjeta de vídeo rediseñada: `preguntas` de Claude con respuestas del director, botón «Generar prompt» y `prompt_final` editable (es el texto exacto que se envía).
- Nuevo `visor_gemini.py`: segundo visor IA que ve el clip con audio (ciego y con contexto) y responde preguntas libres (`--pregunta`); la mesa pinta su resumen (`ficha_ia`) arriba de la tarjeta.
- `cambios_mesa.py` vigila `prompt_final`, `respuestas` y `pedir_prompt` y avisa cuando el director pide generar el prompt.
- `generar_tomas.py` envía `prompt_final` tal cual cuando existe.
- `sembrar_toma_video.py --forzar` ya no borra `ficha_ia`, `correcciones`, `preguntas`, `respuestas`, `prompt_final`, `pedir_prompt` ni `consideraciones`.
- Reglas base nuevas (`CLAUDE_MESA.md`, `REGLAS_PROMPT_OMNI.md` §10, `docs/02_FLUJO_DE_TRABAJO.md`): entender antes de escribir y generar el prompt solo cuando se pide.

## 0.1.0
- Primera versión: mesa, herramientas, escalador portable, `mesa.py`.
