# Cambios

## 0.1.1
- Tarjeta de vídeo rediseñada: `preguntas` de Claude con respuestas del director, botón «Generar prompt» y `prompt_final` editable (es el texto exacto que se envía).
- Nuevo `visor_gemini.py`: segundo visor IA que ve el clip con audio (ciego y con contexto) y responde preguntas libres (`--pregunta`); la mesa pinta su resumen (`ficha_ia`) arriba de la tarjeta.
- `cambios_mesa.py` vigila `prompt_final`, `respuestas` y `pedir_prompt` y avisa cuando el director pide generar el prompt.
- `generar_tomas.py` envía `prompt_final` tal cual cuando existe.
- `sembrar_toma_video.py --forzar` ya no borra `ficha_ia`, `correcciones`, `preguntas`, `respuestas`, `prompt_final`, `pedir_prompt` ni `consideraciones`.
- Reglas base nuevas (`CLAUDE_MESA.md`, `REGLAS_PROMPT_OMNI.md` §10, `docs/02_FLUJO_DE_TRABAJO.md`): entender antes de escribir y generar el prompt solo cuando se pide.

## 0.1.0
- Primera versión: mesa, herramientas, escalador portable, `mesa.py`.
