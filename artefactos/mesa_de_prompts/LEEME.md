# Mesa de prompts (LEEME historico)

> **GUÍA ORDENADA (28 nov 2026): empieza por `docs/00_LEEME_PRIMERO.md`.** Ahí está todo: qué es la mesa, el flujo, el método de prompts, las herramientas, cómo instalarla en otra PC,
> las reglas y el caso T21. Este LEEME es el histórico de la mesa; `docs/` es lo vigente. Para llevarla a otra PC: `empaquetar_mesa.py`, `verificar_instalacion.py` y `plantilla_proyecto/`.

Artefacto propio de Anton para el drama: por pieza se ve el original a clonar, el prompt en español
(editable), consideraciones y extras (antes «aditivos»); se aprueba el prompt y luego cada resultado.

- **NORMA DEL FLUJO: `FLUJO_MESA.md`** (25 nov 2026, respuestas de Anton al cerrar V565) y **cómo se escribe cada prompt: `REGLAS_PROMPT_OMNI.md`**. Leer ambos antes de empezar un drama. Sin lanzador automático ni topes de gasto (la cabecera solo informa); herramientas añadidas: `generar_tomas.py`, `generar_seedance.py`, `pedidos.py`, `aprobados.py`.
- **DESDE EL 24 NOV 2026 LA MESA ES LOCAL** (regla de Anton, sin discusión: la nube de claude.ai tiene tope de 256 MiB y no sirve
  vídeo en HD). Se abre con `trabajo/videos/<Vxx>/ABRIR_MESA.bat` (o `python servidor_local.py --proyecto .` desde la carpeta del
  proyecto) y vive en http://127.0.0.1:8765. Archivos: `servidor_local.py` (servidor, Range para vídeo), `index_local.html` (la
  página), `mesa_local.py` (utilidades de Claude). Datos: `<proyecto>/_mesa_local/items/*.json` y `config/*.json`; medios:
  `_mesa_local/media/<ruta>` o `<proyecto>/<ruta>`. Claude edita los .json directos (o con `mesa_local.py`) y la página se
  refresca sola. `construir_jobs.py --mesa _mesa_local` sigue valiendo. YA NO se usa `Artifact`/`ArtifactData` para la mesa.
- **Fase 8 «Tomas de vídeo (Omni / Flow)»** (24 nov 2026): cada toma = corte original (`CLIPS/orig/T##.mp4`, con audio) + tira de 6
  fotogramas + mi interpretación (quién habla, emoción, miradas, manos, cámara, inicio, fin) + tus correcciones de acting + «qué puede
  fallar» + prompt en español + imágenes de referencia + ruta (API 360 / API 720 / Flow 720) + duración con coste estimado. No se genera
  hasta aprobar el prompt. Resultados lado a lado con el original (play único, ±1 fotograma, velocidad, audio, pantalla completa de los
  dos o solo la generación con zoom 100 %). «Generé esta toma en Flow»: soltar el MP4 (se guarda sin recomprimir en `TOMAS/FLOW/<T>/`).
  «Escena compleja: pedir frame final» crea la tarjeta `FF_<T>` en la fase 8b (Nano Banana 2.1, desde el frame inicial aprobado y el
  último fotograma del original `STILLS/finales/T##.png`). Cabecera: gasto API, créditos de Flow y peticiones de Omni hoy (tope 40).
  **Botón «Mapa de planos (imagen)»** (cabecera de la mesa): genera UNA sola imagen con todos los planos para entregar a su jefe
  (`MAPA_PLANOS.png` y `.jpg` en la carpeta del proyecto; por escenas, cada plano con original | frame aprobado, tiempos, tipo y frase
  en español). Escenas y título salen de `_mesa_local/config/escenas.json` y `proyecto.json`. Línea de comandos: `mapa_planos.py --imagen`.
  Ruta por defecto (Anton): API 360p y, al aprobar el clip, Nomos a 1080 en ComfyUI; no se regenera a 720 (720 solo si a 360p no se
  puede juzgar una cara o un texto). Mapa de planos: `mapa_planos.py --escenas "1-11:Recamara,..."` -> `MAPA_PLANOS.html`.
  Preparar clips: `preparar_clips.py --video REF\<video>.mp4`; resultados de API: `mesa_local.py add --via api --res 360p --coste X`.
  Si se cambia el código del servidor hay que cerrar el viejo antes (`CERRAR_MESA.ps1` en la carpeta del proyecto). Para dejarlo
  corriendo sin depender de ninguna terminal: `INICIAR_MESA_FONDO.ps1` (en la carpeta del proyecto, junto a `ABRIR_MESA.bat`).
- (Histórico) `index.html`: versión de la nube de claude.ai, `db`; sustituida por la local.
- Datos (base del artefacto): colección `items` (una pieza por documento) y `config/aditivos`, `config/fases`.
- Campos de `items`: `fase, orden, titulo, subtitulo, modelo, formato, depende, estado
  (pendiente|aprobado|corregir), nota_estado, consideraciones, aditivos[ids], refs[{path,nota}],
  resultados[{path,estado,nota}], prompt_es`.
- Prompt final enviado = `prompt_es` + `Consideraciones: ...` + extras activos (una línea cada uno: los marcados a mano y los automáticos de la fase, `aditivos_meta.py`).
- Imágenes con Nano Banana 2.1. Los resultados se añaden a `resultados` y se publican como ficheros
  junto a la página (`res/...`).
- Resultados: `{path, v, origen (prompt|retoque), de (versión base), estado, nota, prompt}`. Cada
  versión nueva se añade al lado de las anteriores; el prompt enviado se guarda en la tarjeta.

## Reglas del flujo (validadas por Anton el 21 nov 2026, fase 1 del V565)

1. Cada fase: Claude siembra las piezas con su prompt en español; Anton edita y aprueba el prompt;
   Claude lanza todo el lote cuando Anton dice "lanza"; Anton aprueba cada resultado.
2. **Ajuste sobre una imagen ya generada = retoque con ESA imagen como referencia.** Solo si hay que
   cambiar a la persona se cambia el prompt y se genera desde cero.
3. Imágenes siempre con Nano Banana 2.1. Cada resultado nuevo se mira antes de enseñarlo y se
   cuenta el coste en el resumen.
4. Extras (aditivos) que contradicen el prompt (p. ej. "ropa idéntica" cuando el vestido cambia) no se envían y se avisa.
5. «Consideraciones» es solo lo que se envía al modelo; las notas internas van en subtítulo o en la ficha.
6. Al cerrar cada fase o gate se pregunta a Anton si funcionó y si hay mejoras.
7. Las herramientas son un repo propio (`herramientas/`), no parte del git de `creative`.

8. Herramientas de apoyo (en esta carpeta): `construir_jobs.py` arma el jobs.json con el prompt exacto de la mesa
   (aborta si el prompt no está aprobado); `resultados_a_mesa.py` prepara los JSON de resultados para subirlos con
   ArtifactData `file_path`. Ojo: pasarle la clave del jobs correcta, o sobrescribe resultados con datos viejos.
9. Fase "Pruebas (fuera del flujo)" para ensayos que no tocan lo aprobado. Una fase puede ser de texto (p. ej. Voces):
   sin imágenes, el prompt es la frase que se pega en las tomas.
10. Cuando una referencia completa ancla el cuerpo o la edad, se pasa solo la cara recortada y el resto se pide por prompt.

Estado: validado en retratos, hojas y voces (Anton, 21 nov 2026, sin mejoras). Siguiente uso: escenarios, imágenes de escena y vídeo.
