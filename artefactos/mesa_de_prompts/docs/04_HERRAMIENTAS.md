# 04 · Las herramientas, por propósito

Hay unos 120 scripts de Python. Aquí van agrupados por **para qué sirven**. Para el uso exacto de cada uno (argumentos, entradas, salidas) ver `referencia_herramientas.md`,
que se genera de sus docstrings con `generar_referencia_herramientas.py` y por eso no se desactualiza.

Todos se lanzan **desde la carpeta del proyecto**: `python ..\..\..\herramientas\<área>\<script>.py …`. `herramientas/_comun/pbb.py` da `PROY` (el proyecto actual, o la variable
`PBB_PROYECTO`), `salida(area)` (carpeta `_salidas/<área>/`) y `COMFY_API` (por defecto http://127.0.0.1:8188).

## A. La mesa y su ciclo de vida (`artefactos/mesa_de_prompts/`)

- `servidor_local.py`: el servidor de la mesa (puerto 8765).
- `mesa_local.py`: utilidades de Claude para editar tarjetas (`add`, `set`, `ver`, `estados`).
- `detectar_cortes.py`, `preparar_clips.py`: cortes del original y sus clips, tiras y últimos fotogramas.
- `sembrar_toma_video.py`, `validar_specs.py`: crear la tarjeta de una toma desde un spec y validarlo antes.
- `generar_tomas.py` (Omni por API, 360p), `generar_seedance.py` (Seedance 2.5 Pro por Magnific): lanzar una toma y registrar el resultado.
- `aprobados.py`: copia y escala a `APROBADOS_1080/` lo aprobado (lo llama el servidor).
- `pedidos.py`, `ver_cambios.py`, `ver_revision.py`: pedidos de Anton, qué cambió en cada tarjeta, estado de la revisión.
- `construir_jobs.py`, `jobs_desde_mesa.py`, `jobs_limpiar_planos.py`: armar los `jobs.json` de `gemini_run.py` desde las tarjetas.
- `agregar_resultado.py`, `resultados_a_mesa.py`, `reunir_aprobadas.py`, `sembrar_planos.py`, `preparar_manuales.py`, `hoja_resultados.py`: apoyo a las fases de imágenes y a las tomas manuales.
- `mapa_planos.py`, `mapa_simple.py`: el mapa de planos en una imagen (también desde el botón de la mesa).
- `index_local.html`: la página de la mesa; `index.html`: versión antigua de la nube (histórica).

## B. Entender una toma (el método profundo)

- `mapa_acciones.py`: una imagen con un fotograma cada 0,5 s (o menos) y su segundo; con `--palabras` añade el audio por instante.
- `checklist_toma.py`: **el sistema local actual**: checklist → línea de tiempo con eventos, cámara, audio, dudas y tiras densas.
- `describir_toma.py`: versión anterior (describe en abierto por pasadas); útil de comparación, pero el checklist es más fiable.
- `audio/palabras_toma.py`: palabras con tiempos y pausas de un clip (ElevenLabs STT).

## C. Audio y voz

- `audio/`: `aislar_voz.py` (quita ruido y voces de fondo), `alinear_musica.py`, `separar_musica.py` (aísla la música de un vídeo; usa un entorno aparte `trabajo/_tools/venv_demucs`), `separar_stems_demucs.py` (los 4 stems de demucs y dos mezclas de música, A sin batería y B con ella, para elegir de oído), `unir_trozos.py`.
- `voz/`: `cambiar_voz.py` (voice changer de ElevenLabs conservando el tiempo), `clonar_voz_y_vo.py`, `vo_dialogo.py` y `vo_dialogue.py` (voz en off con Text to Dialogue).
- `qc/`: `qc_stt_tomas.py`, `stt_una_toma.py`, `stt_palabras.py`, `guion_vs_audio.py` (comparan la voz con la frase esperada).

## D. Escalado a 1080p

- `escalado/escalar_comfy.py`: el flujo **«upscale basic» (2xNomosUni + lanczos)** por la API de ComfyUI. Es el estándar de Anton.
- `escalar_mesa.py`, `escalar_finales.py`: escalan los aprobados de la mesa o de un vídeo entero. `comparativa_escalado_video.py`, `pagina_comparar_escalado.py`: comparan antes y después.
- Probados y **descartados** (por lentos o por no gustar): `escalar_seedvr2.py`, `escalar_minimax_h3.py`, `escalar_wan_lowram.py` (se conservan como referencia).

## E. Vídeo por API

- `video/seedance_directo.py`, `seedance_lote.py`, `seedance_magnific.py`: Seedance 2.5 Pro por Magnific sin node (Python). La clave se lee de `MAGNIFIC_API_KEY`.
- `omni/`: `preparar_tomas.py`, `lanzar_tomas.py`, `rehacer_lote.py`, `rehacer_tomas_v561.py`, `generar_vo_omni.py`: flujo anterior de lotes de Omni (V462-V561); el flujo actual usa `generar_tomas.py`.
- De la skill `drama-ad-machine` (en git, `.claude/skills/drama-ad-machine/scripts/`): **`gemini_run.py`** (el motor: imágenes con Nano Banana y vídeo con Omni por la API de Gemini), **`qc.py`** (QC de voz),
  `assemble.py`, `contact_sheet.py`, `mirada.py`, `objeto.py`, `sfx.py`, `tts.py`, `verificar_cobertura.py`, entre otros.

## F. Imagen y color

- `imagen/`: `componer_paquete.py`, `integrar_paquete.py`, `retoque_paquete_zoom.py` (el paquete real sobre la imagen generada), `integrar_cara.py`, `inpaint_zimage.py` (relleno local con Z-Image Turbo), `transferir_iluminacion.py`, `ensanchar_zona.py`, `cuadricula.py`, `mascara_cara.py`.
- `color/`: igualar el color entre planos y respecto al original: `igualar_color.py` (paso fijo tras las imágenes de escena), `igualar_neutros.py`, `medir_color.py`, `medir_vecinos.py`, `color_nucleo.py`, `escenas_desde_mapa.py`.

## G. Mirada

- `mirada/`: medir y corregir hacia dónde miran los personajes (MediaPipe vía ComfyUI y Z-Image): `medir_mirada.py`, `medir_todos.py`, `mirada_auto.py`, `mirada_bucle.py`, `corregir_miradas.py`, `comparar_ojos.py`, `mediapipe_ojos.py`, `zimage_mirada.py`.

## H. Mapas, referencia, comparativas y revisión

- `mapa-planos/` (`construir_mapa.py`, `mapa_final.py`), `referencia/` (`hojas_cortes.py`, `hojas_fichas.py`, `mapa_visual.py`): fichar y mapear los planos del original.
- `comparativa/`: lado a lado del final contra la referencia (`comparar_final_vs_referencia.py`, `comparar_planos.py`, `hoja_comparativa.py`, `hoja_puntos.py`).
- `revision/`: artefactos de revisión plano a plano con check/cruz.

## I. Montaje y subtítulos (`premiere/`)

Pensadas para el flujo de Anton con Premiere (transcripción exportada en JSON). **Con CapCut u otro editor** se parte del SRT que exporte: `comprobar_segmentacion_srt.py` y `aplicar_correcciones_srt.py` valen para cualquier SRT.

`subs_por_sentido.py` (SRT cortando por sentido desde una transcripción de Premiere), `subs_desde_transcripcion.py`, `generar_srt_subs.py`, `subs_karaoke_mov.py`, `aplicar_correcciones_srt.py`,
`comprobar_segmentacion_srt.py` (comprueba un SRT contra la guía de segmentación), `volcar_transcripcion.py`, `extraer_vo_audio.py`, `resumir_json.py`.

## I2. Placa final, subtítulos karaoke y placas EXR

- `video/placa_final_alfa.py`: placa de cierre (título de marca, tres cajas con check, CTA neón y flechas) en .mov ProRes 4444 con alfa, 1080x1920 a 25 fps; clon de la de V569 con copy de Selvia, copy editable por JSON.
- `video/subs_karaoke_mov.py`: subtítulos karaoke (palabra que suena en amarillo) en .mov con alfa desde el guion (`PERSONAJE: frase`) y la transcripción por palabra; manda el guion sobre el transcriptor (marcas y cifras) y avisa de lo que no suena.
- `video/recodificar_edicion.py`: recodifica `APROBADOS_1080` para editar en Premiere (un fotograma clave cada 12 y tope de bitrate). Cierra Premiere antes.
- `exr/`: `placa_a_comfy.py` (placa EXR a lienzo float32 + máscara para ComfyUI) y `compara_generado.py` (qué tocó el relleno de la placa). Instala OpenImageIO solo en `exr/_libs/` (fuera de git).

## J. Utilidades

- `comfy/ver_nodos.py`: vuelca la definición de nodos de ComfyUI para escribir flujos por API sin abrir la interfaz.
- `_comun/pbb.py`: ayudas comunes.
- `_archivo/<proyecto>/`: scripts de un solo lote, solo como referencia.

## Qué necesita cada grupo

- **Solo Python y ffmpeg**: casi todo lo de la mesa, mapas, cortes, QC de lotes.
- **Claves**: `GEMINI_API_KEY` (imágenes y Omni), `ELEVENLABS_API_KEY` (STT, voz), `MAGNIFIC_API_KEY` (Seedance).
- **ComfyUI abierto**: escalado, mirada, máscaras de cara.
- **GPU NVIDIA y llama.cpp**: `checklist_toma.py` y `describir_toma.py` (modelos Qwen3-VL).
- **Whisper local**: `checklist_toma.py`, `describir_toma.py` (CPU basta; ~30 s por clip corto).
