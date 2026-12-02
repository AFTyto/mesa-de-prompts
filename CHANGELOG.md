# Cambios

## 0.1.3 - motores a mano y retoques de la mesa
- Motores a mano seleccionables por tarjeta (selector «A mano (Magnific web, sin API)»): **Seedance 2.5** y **Minimax H3**. Cada uno tiene su propio prompt editable (`prompt_seedance`, `prompt_minimax_h3`), duración sugerida e imágenes en orden de referencia, y el clip subido entra «por revisar» con el motor anotado.
- Nueva biblioteca por modelo en `formulas/modelos/` (`seedance_2_5.json`, `minimax_h3.json`): estructura, sintaxis de referencias, diálogo y audio, tiempos, cámara, qué evitar y plantilla. Son guías de terceros, marcadas `sin_evaluar` hasta confirmarlas con clips reales.
- `CLAUDE_MESA.md`: regla para escribir el prompt del modelo manual (no el de Omni). `generar_tomas.py` salta las tarjetas con motor manual; `cambios_mesa.py` avisa de ediciones en ambos prompts.
- Esquina de la mesa: solo `v0.1.x`.
- `aprobados.py`: recorte de 1-2 px para 1080x1922; `aprobados_imagenes.py`: las versiones de TOMAS/APROBADAS pasan a `TOMAS/_versiones`; `escalar.py` acepta salida .mp4/.mov/.mkv/.webm.
- Herramientas de voz: `voz/muestra_voz.py` y `voz/swap_voz_por_hablante.py`.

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
