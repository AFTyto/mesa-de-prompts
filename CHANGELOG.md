# Cambios

## 0.1.4.1 - escalado bajo control (interruptor en la barra + escalada en secuencia)
- **Interruptor `Escalado auto` en la barra superior** (es de la PC: queda en `~/.mesa_prompts/escalado.json`, no en el proyecto). Encendido es el comportamiento de siempre: al aprobar un clip se escala a 1080 y se copia solo a `APROBADOS_1080/`. **Apagado, al aprobar no se escala nada** — así se trabaja con Claude, que ya ocupa la VRAM. La tarjeta lo dice: «Clip aprobado · falta pasarlo a 1080 aprobados · Escalado automático APAGADO».
- **Botón «Escalar todos» (en la barra, al lado del interruptor):** escala TODOS los clips aprobados que faltan, **uno detrás de otro** (nunca a la vez), y salta lo que ya está al día. Está desactivado con el interruptor encendido y mientras la escalada está en curso. La barra va contando `i/total · toma` y al acabar resume: «N a 1080 · M ya estaban hechos · K sin clip». Estado en `_mesa_local/escalada_estado.json`; `/api/state` lo saca fuera del sello (no repinta la página).
- `aprobados.py`: nueva `escalar_todos()` (el mismo bucle en orden de secuencia con resumen `escalados / al_dia / sin_clip / retirados / errores`); `--todo` la usa igual. `/api/escalado` y `/api/escalar-todos` en el servidor (409 si ya hay una escalada en curso), contador de clips pendientes en `/api/state`, y el registro de uso anota `escalada`. La consola de la mesa dice al arrancar cómo está el interruptor.
- Documentación: `FLUJO_MESA.md` §6, `docs/01_LA_MESA.md`, catálogo regenerado.
- Servidor: un POST cuyo cuerpo no se leía dejaba bytes sueltos en la conexión (HTTP/1.1 sigue abierta) y la siguiente petición llegaba partida — la página recibía un 501 en `/api/state` y un «No hay conexión» que era falso. Ahora `do_POST` lleva la lectura contada y descarta lo que sobra; con cuerpo por trozos cierra la conexión. La página solo avisa de desconexión tras dos fallos seguidos.

## 0.1.4 - flujo cerrado, registro de uso y errores evitables
- **Flujo cerrado por escenas:** `arco_gemini.py` lee el vídeo original una vez (escenas, lados, insertos, errores heredados) y `escenas.py` siembra los escenarios; compuerta «toma lista para prompt» y toma piloto por escena (`preparacion.py`); lecciones de prompt por familia con balance de errores (`lecciones.py`, `contexto_toma.py`); `formulas/acciones.json` y `formulas/lecciones.json`.
- **Registro de uso** (`uso_log.py`, `uso_informe.py`): clics, guardados, errores y notas (F8 o botón Nota) en `_mesa_local/uso/uso.jsonl`, para ver qué sobra y qué falta. Informe por proyecto con tiempo, acciones, ciclos de corrección y coste del chat.
- **Barra superior fija:** proyecto, menú de fases con el estado de cada una (flechas y teclado), `● Conectada` (avisa si el servidor cae), Nota, tema y `⏻ Apagar` (cierra la mesa y sus procesos hijos). Filtros y modos de la fase de vídeo en una segunda fila. Probada a 960 px.
- **Extras (antes aditivos):** sección plegada en cada tarjeta; las frases de uso casi fijo se añaden solas según la fase (`aditivos_meta.py`) y se quitan por tarjeta. El prompt que se ve es el que se envía (`generar_tomas.py`, `construir_jobs.py`, `preparar_manuales.py`).
- **Mejoras de revisión:** aprobar o pedir cambios con un filtro activo pasa a la siguiente pieza del filtro; el audio de la generación suena por defecto; «Copiar prompt completo» (duración, formato, resolución, audio y referencias) para generar a mano.
- **Límites contra gasto y errores repetidos:** `generar_tomas.py` no lanza la tercera tirada sin aprobar sin `--otra-estrategia`, rechaza una resolución distinta de la ruta de la tarjeta sin `--forzar-res` y se detiene con `_mesa_local/STOP`. Las lecciones nuevas son de ámbito `proyecto` salvo `--ambito regla`.
- **Validadores y bloques de prompt:** `validar_specs.py` rechaza fades, transiciones y palabras que el personaje no debe decir; bloques `habla_natural`, `paquete_integracion` y `sin_transiciones`; `imagen/nkd_klein3_generar.py` rechaza cajas con la proporción del objeto equivocada.
- **No sobrescribir:** `_comun/salida_segura.py` en las herramientas de subtítulos y overlays (guardan `_v2`, `_v3`). `subs_karaoke_mov.py` avisa de que la entrega va en cajas.
- **Herramientas nuevas:** subtítulos en cajas, caja gris y píldora (`video/subs_*_mov.py`), `rotulo_oferta_mov.py`, `placa_final_alfa.py`, `paquete_estandar.py`, flujos Klein/NKD (`imagen/`), `audio/separar_stems_demucs.py`, `identificar_musica_shazam.py`, `sfx_desde_lista.py`, `bucle_edicion_nb.py`, `igualar_color_clip.py`, `paquete_parche_clip.py`, `exr/`. Los scripts de un solo lote de V735 pasan a `_archivo/V735/`.
- Documentación al día (`FLUJO_MESA.md`, `CLAUDE_MESA.md`, `LEEME.md`, `docs/`), catálogo de scripts regenerado y lista de mejoras pendientes en `docs/MEJORAS_V611.md`.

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
