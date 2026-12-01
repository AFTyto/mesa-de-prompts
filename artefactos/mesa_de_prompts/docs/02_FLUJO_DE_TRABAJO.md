# 02 · El flujo de trabajo, de un vídeo de referencia a clips aprobados

Todos los comandos se lanzan **desde la carpeta del proyecto** (`trabajo/videos/<Vxx>/`). Se abrevia `HERR = ..\..\..\herramientas`.
Los scripts leen y escriben en el proyecto; nunca escriben dentro de `herramientas/`.

## 0. Preparar el proyecto

Crear `trabajo/videos/<Vxx>/`, copiar ahí `plantilla_proyecto/` (scripts de arranque y configuración vacía) y dejar el vídeo original en `REF/`. Ver `05_INSTALAR_EN_OTRA_PC.md`.

## 1. Las piezas visuales previas (fases 1-5)

Retratos, hojas de personaje, voces, escenarios y paquete. Cada fase: **Claude siembra las tarjetas con su prompt → Anton edita y aprueba el prompt → Claude lanza el lote
cuando Anton dice «lanza» → Anton aprueba cada resultado**. Las imágenes siempre con **Nano Banana 2.1** (API de Gemini). Un ajuste sobre una imagen ya aprobada es un
**retoque con esa imagen como referencia**, no un prompt nuevo desde cero. Herramientas: `jobs_desde_mesa.py`, `construir_jobs.py` (arman el `jobs.json` con el prompt
exacto de la tarjeta) y `gemini_run.py` (de la skill `drama-ad-machine`).

## 2. Cortes y clips del original

1. **Cortes**: lo que importa es **confirmar cuántos planos hay y dónde empieza cada uno**, con la herramienta que cada persona use. Anton lo confirma con el **MCP de Premiere** (es opcional y personal); los demás pueden usar **CapCut** o su editor, mirar una hoja de contactos o anotar los tiempos a mano. La mesa solo necesita un `cortes_premiere.json` con este formato: `{"inicios": [0.0, 3.2, 6.8], "fin": 12.4}` (segundos; el nombre del fichero es histórico). `detectar_cortes.py --video REF\<video>.mp4` detecta con ffmpeg y escribe
   `cortes_premiere.json`; los falsos (zoom, movimiento fuerte) se descartan a mano mirando una hoja de contactos.
2. **Clips**: `preparar_clips.py --video REF\<video>.mp4` deja `CLIPS/orig/T##.mp4` (el corte exacto, con audio), `CLIPS/tira/T##.jpg` (6 fotogramas) y
   `STILLS/finales/T##.png` (último fotograma). `--union 44 45` junta cortes falsos que son un solo plano.

## 3. Frames iniciales aprobados

Cada toma arranca de un frame aprobado (`TOMAS/APROBADAS/T##.png`), por ejemplo el swap de personajes sobre el fotograma original. Los frames originales no se tiran:
quedan los respaldos `T##_anterior_<motivo>.png`.

## 4. Entender la toma (aquí empieza el método profundo)

1. `mapa_acciones.py T##` → una imagen con un fotograma cada 0,5 s. Claude la mira y hace **su propio análisis**.
2. **Segundo visor IA (v0.1.1):** `visor_gemini.py T## [T##...]` manda el corte original con audio a un modelo de Google (clave `GEMINI_API_KEY`, la misma de las imágenes) en dos pasadas (ciega y con contexto de la historia) y guarda `CLIPS/mapa/T##.visor_gemini.json`. Para una duda concreta (recorrido de cámara, puertas, manos): `--pregunta "..."` (≈ $0,02). La coreografía de cámara se pregunta ANTES de escribir el prompt.
3. Claude contrasta su lectura con la del visor y la del director, y escribe en la tarjeta el campo `ficha_ia` (conclusiones, discrepancias, dudas); la mesa lo pinta arriba de la tarjeta.
4. Claude deja las dudas como `preguntas` de la tarjeta; el director las contesta en la mesa (`respuestas`). Claude **no escribe el prompt todavía**.

Detalle en `03_METODO_DE_PROMPTS.md`.

## 5. Escribir el prompt y sembrar la tarjeta

**El prompt se escribe cuando el director pulsa «Generar prompt» (v0.1.1):** la mesa guarda `pedir_prompt`; `cambios_mesa.py` lo avisa («PIDE QUE GENERES EL PROMPT»); Claude lee preguntas respondidas, correcciones y consideraciones, escribe el prompt en `prompt_final` y pone `pedir_prompt` a 0. El `prompt_final` es una caja editable y es EXACTAMENTE el texto que se envía (sin consideraciones ni aditivos añadidos). Las tarjetas antiguas (sin `preguntas`) siguen con `prompt_es`.

Claude escribe el prompt con la estructura fija y las reglas de `REGLAS_PROMPT_OMNI.md`, y lo guarda en un **spec** (`_mesa_local/seed_video/T##.json`).
`validar_specs.py` lo comprueba (campos, duración 3-15 s, máx. 6 referencias, frame inicial primero, sin etiquetas `@ImageN`, sin palabras que rebajan la emoción, y que cada frase del
diálogo esté en el prompt). `sembrar_toma_video.py --toma N` crea la tarjeta `V_T##.json` rellenando lo mecánico.

## 6. Aprobar el prompt

Anton lo lee en la mesa, lo edita si quiere y lo aprueba. **Hasta ese momento no se genera nada.**

## 7. Generar

- **Omni 1.2 Flash por API, 360p** (por defecto): `generar_tomas.py --ids V_T05,V_T06`. Una tirada por toma, QC automático de voz (ElevenLabs STT), registra el resultado como
  «pendiente». No hay lanzador automático: Claude lanza a mano.
- **Seedance 2.5 Pro por Magnific** (planos complejos o bloqueados por moderación): `generar_seedance.py V_T## --res 720p --duracion N --prompt-archivo … --refs …`; la voz
  se pasa después por el voice changer de ElevenLabs (lo hace Anton).
- **Flow** (producto/paquete): Anton lo hace a mano y sube el MP4 en la tarjeta.

## 8. Revisar el clip generado

Claude mide lo que se puede medir y Anton juzga lo demás:
- `palabras_toma.py TAKES\T##_v1.mp4`: palabras con tiempos y **pausas** (de fin a inicio).
- `mapa_acciones.py T## --clip TAKES\…mp4 --paso 0.6 --fin 9.9` y zoom a una zona (ffmpeg `crop`+`scale`).
- Anton ve el clip al lado del original: acting, mirada, voz, contacto con objetos.
Una corrección de Anton = **versión nueva del prompt** (y del clip). Lo que sume información sobre cómo mejorar un prompt se añade al **registro de correcciones**.

## 9. Aprobar y escalar

Un clip aprobado se copia y escala solo a `APROBADOS_1080/<Vxx>_T##.mp4`: `aprobados.py` (lo llama el servidor) usa el flujo de ComfyUI «upscale basic» (**2xNomosUni + lanczos**,
`escalar_comfy.py`). Con 1080p ya (Flow, paquetes) se copia sin reescalar. Si ComfyUI no está abierto, la tarjeta avisa y se completa con `aprobados.py --todo`.
Si cambia la versión aprobada, la anterior pasa a `_retirados/`. **Con `APROBADOS_1080/` basta como entrega** para el montaje.

## 10. Montaje (lo hace Anton; cada persona con su editor)

El montaje se hace en el programa que cada uno use (Premiere en el caso de Anton; CapCut u otro en los demás). Las herramientas de `premiere/` que parten de una transcripción asumen el JSON que exporta Premiere; con otro editor se parte del **SRT exportado**, y `comprobar_segmentacion_srt.py` y `aplicar_correcciones_srt.py` valen para cualquier SRT.

Música y sonido: los pone Anton (si lo pide, `separar_musica.py` aísla la música del original). Subtítulos: estilo según el original, segmentados por sentido
(`subs_por_sentido.py`, `comprobar_segmentacion_srt.py`), siempre en minúsculas salvo inicio de frase y nombres propios.

## 11. Cierre

- **Informe de costes** con la plantilla fija: título en negrita «Coste de V<n>: ≈ $<total> (estimado, a tarifa publicada)» y una viñeta por rubro (imágenes, clips por API,
  otros generadores, voces/STT, local $0).
- Registro de aprendizajes en `REGLAS_PROMPT_OMNI.md`; las reglas generales, a `06_REGLAS_CLAVE.md`.

## Normas que atraviesan todo el flujo

- **Una tirada por toma.** Una vez que sale un clip, no se regenera hasta que Anton vea el acting. Si Omni bloquea por moderación, el bloqueo no se cobra y se reintenta.
- **Sin topes de gasto**, pero se dice el coste estimado antes de lanzar y se informa el total.
- **Tomas extra**: `-ext1`, `-ext2` tras el número de la toma a la que siguen. Nunca se numeran después de la última toma.
- **Nada se borra**: lo viejo pasa a `_retirados/`.
- **Una variable cada vez** al probar una variante, comprobando con un diff párrafo a párrafo contra el prompt que funcionó (lección de T21 c/d).
