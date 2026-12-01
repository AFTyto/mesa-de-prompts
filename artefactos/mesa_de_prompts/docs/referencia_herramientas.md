# Referencia de herramientas (generada de los docstrings)

Generada el 01/12/2026 09:05 con `generar_referencia_herramientas.py`. No editar a mano: se regenera. Para el mapa por propósito, ver `04_HERRAMIENTAS.md`.


## herramientas/_comun

### `pbb.py`

> Ayudas comunes de las herramientas PBB (Creative). Se importa desde cada herramienta con:
>     sys.path.insert(0, <carpeta herramientas/_comun>); from pbb import PROY, salida
> 
> PROY    = carpeta del proyecto donde se trabaja (por defecto, el directorio actual; se puede fijar con la variable PBB_PROYECTO).
> salida  = carpeta donde cada herramienta deja sus resultados: <PROY>/_salidas/<area>/ (se crea sola).
> Regla: las herramientas nunca escriben dentro de herramientas/; leen y escriben en el proyecto desde el que se lanzan.

Paquetes de terceros: ninguno · Variables de entorno: COMFY_API, PBB_PROYECTO · 31 líneas


## herramientas/artefactos/mesa_de_prompts

### `agregar_resultado.py`

> Mesa de prompts - prepara el JSON para anadir UN resultado nuevo (conservando los anteriores con su estado y notas) a una tarjeta.
> Para resultados que no salen de un jobs.json (p. ej. un ajuste de color local).
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\agregar_resultado.py --mesa _mesa/rev --id A_T67 --path res/swap_A_T67_v3.png \
>         --version 3 --origen retoque --de 2 --prompt "Texto que explica como se hizo" [--prompt-es-json _mesa/rev/T03_prompt_nuevo.json]
> Escribe <mesa>/res_<id>.json con {"resultados": [...]} y, si se pasa --prompt-es-json, tambien "prompt_es".

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 38 líneas

### `aprender_criterios.py`

> Mesa de prompts - aprende de lo que Anton APRUEBA o pide corregir: cruza, en todos los proyectos con mesa, las transcripciones por palabra de los clips (campo `stt` de cada resultado,
> ver transcribir_tomas.py) con el veredicto (aprobado / corregir) y saca que rasgos del AUDIO se parecen a lo que aprueba: ritmo (palabras/s), pausas, cuando empieza a hablar, margen al final,
> alucinaciones, frases que faltan, largo del dialogo, duracion del clip.
> Es una guia para que Claude escriba mejores prompts y una nota orientativa por toma; NO sustituye la revision visual del director (acting, mirada, voz y fisica no se miden aqui).
> 
> Uso (desde cualquier carpeta; mira los proyectos hermanos de trabajo/videos/ con _mesa_local):
>   python <repo>/herramientas/artefactos/mesa_de_prompts/aprender_criterios.py [--proyectos V565,V623] [--recalcular]
> Salida: criterios_aprendidos.json (tablas por rasgo) y criterios_aprendidos.md (informe legible) junto a este script.
> HALLAZGO (30 nov 2026, 139 clips de V565 y V623): los rasgos del AUDIO NO predicen si Anton aprueba (validacion cruzada dejando uno fuera: AUC 0,32, peor que el azar), asi que NO se pone nota por toma.
> Lo que si ensena el informe son los MOTIVOS de las correcciones (notas de Anton), que son visuales y de acting: se usan para escribir mejores prompts.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 161 líneas

### `aprobados.py`

> Mesa de prompts - carpeta de tomas APROBADAS en 1080 con el nombre de la secuencia.
> 
> Cuando un clip queda APROBADO en la mesa (o Anton sube uno hecho en Flow, que entra ya aprobado), se copia solo a
> <proyecto>/APROBADOS_1080/<Vxx>_T##.mov  (p. ej. V565_T01.mov; la union T44+T45 queda como V565_T44.mov), para seguir la secuencia del montaje.
>   - clip de API a 360p: se escala a 1080 y se copia el 1080;
>     se escala con el ESCALADOR PORTABLE (escalador_portable/escalar.py: receta de upscale basic 65 % Nomos + 35 % lanczos + grano, ONNX, vale en AMD/NVIDIA/CPU, sin ComfyUI).
>   - clip que ya es >= 1080 (Flow, paquetes): no se reescala.
>   - FORMATO DE ENTREGA (decidido por Anton el 30 nov 2026, automatico): ProRes .mov, todo fotograma clave (decodifica rapido en Premiere), audio PCM 48 kHz, 10 bits 4:2:2,
>     con el perfil elegido por la duracion para que el peso no se dispare (~22 MB/s HQ, ~15 MB/s 422, ~10 MB/s LT a 1080x1920 y 24 fps; un clip pesa como maximo ~180 MB):
>       hasta 8 s -> ProRes 422 HQ · hasta 12 s -> ProRes 422 · mas de 12 s -> ProRes 422 LT.
>     TAKES_1080/ conserva el escalado en mp4 (intermedio); lo que se monta es APROBADOS_1080/*.mov. Los .mp4 antiguos ya recodificados se respetan mientras esten al dia.
>   - si Anton cambia la version aprobada, la carpeta se actualiza; si deja de haber clip aprobado, el archivo viejo pasa a APROBADOS_1080/_retirados/ (no se borra nada).
> Lo llama el servidor de la mesa tras guardar una tarjeta V_T## y se puede lanzar a mano (desde trabajo/videos/<Vxx>/):
>   python <repo>\herramientas\artefactos\mesa_de_prompts\aprobados.py --todo        (revisa todas las tarjetas)
>   python <repo>\herramientas\artefactos\mesa_de_prompts\aprobados.py V_T05          (una)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 209 líneas

### `aprobados_imagenes.py`

> Mesa de prompts - las IMAGENES aprobadas (selfies, hojas de personaje, escenarios, paquete) pasan solas a su carpeta.
> 
> Cuando un resultado de imagen queda APROBADO en la mesa, se copia a la carpeta del proyecto con el nombre de siempre (el de V565):
>   fase retratos   (tarjeta ret_<n>)   -> CAST/<n>_front.png   (el aprobado vigente)  +  CAST/<n>_retrato_v<N>.png   (esa version, queda de archivo)
>   fase hojas      (tarjeta <n>)       -> CAST/<n>_sheet.png   (el aprobado vigente)  +  CAST/<n>_sheet_v<N>.png     (esa version, queda de archivo)
>   fase escenarios (tarjeta esc_<x>)   -> ENV/<x>.png          +  ENV/<x>_v<N>.png
>   fase producto   (tarjeta <p>)       -> ENV/<p>.png          +  ENV/<p>_v<N>.png
>   fase swapA      (tarjeta A_T##)     -> TOMAS/APROBADAS/T##.png  +  TOMAS/APROBADAS/T##_swap_v<N>.png   (el frame inicial aprobado de la toma)
> <n> es el campo "archivo" de la tarjeta si lo tiene (p. ej. patricia_hinchada) y si no, el id sin el prefijo. Nada se borra: si cambia el
> aprobado vigente, el anterior pasa a <carpeta>/_retirados/.
> El servidor de la mesa lo llama al guardar una tarjeta con resultados; a mano, desde trabajo/videos/<Vxx>/:
>   python <repo>\herramientas\artefactos\mesa_de_prompts\aprobados_imagenes.py --todo      (revisa todas las tarjetas de esas fases)
>   python <repo>\herramientas\artefactos\mesa_de_prompts\aprobados_imagenes.py ret_patricia (una)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 112 líneas

### `calcular_linea_base.py`

> Mesa de prompts - LINEA BASE de un proyecto: cuantas tiradas, cuanto coste y que % de tomas se aprueban a la primera, por complejidad. Local de Anton: no se commitea.
> Sirve para comparar un IA Drama nuevo con el anterior (la «prueba de fuego»): se lanza en cada proyecto y se comparan los JSON.
> 
> Uso (desde trabajo/videos/<Vxx>/):  python <repo>\herramientas\artefactos\mesa_de_prompts\calcular_linea_base.py [--salida docs\linea_base_V565.json]
> Solo cuenta las tomas OFICIALES (ids V_T<n>; no las tarjetas de prueba V_T21B...). Aviso: «aprobado» mide ACEPTACION, no excelencia; conviene guardar ademas
> una nota de calidad por toma (rubrica en docs/PDF o 03_METODO_DE_PROMPTS.md).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 62 líneas

### `cambios_mesa.py`

> Mesa de prompts - QUE HA CAMBIADO EL DIRECTOR desde la ultima vez que Claude miro. Es lo primero que Claude ejecuta al empezar o retomar un turno con la mesa abierta.
> 
> El director edita y aprueba en el navegador; Claude no se entera solo. Este script compara cada tarjeta de <proyecto>/_mesa_local/items/ con la foto guardada la ultima vez
> (<proyecto>/_mesa_local/.visto.json) y cuenta: tarjetas nuevas, estado (pendiente/aprobado/corregir), nota de estado, prompt editado (con +palabras y -palabras),
> consideraciones, aditivos, y por cada resultado su estado y su nota (ahi van las correcciones de acting, mirada, etc.).
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\cambios_mesa.py            # muestra lo nuevo
>     python <repo>\herramientas\artefactos\mesa_de_prompts\cambios_mesa.py --marcar   # lo muestra y lo da por leido (siguiente vez solo saldra lo posterior)
>     python ... --todo                                                                  # ignora la foto: resumen de todas las tarjetas con algo pendiente
> Primera vez (sin foto): todo cuenta como nuevo; Claude debe usar --marcar tras leerlo.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 94 líneas

### `checklist_toma.py`

> Mesa de prompts - CHECKLIST POR TOMA: linea de tiempo de eventos con modelo de vision local + medidas por codigo. Local de Anton: no se commitea.
> 
> Flujo (idea de Anton, 28 nov 2026): 1) Claude mira el mapa de acciones (mapa_acciones.py) y escribe un CHECKLIST corto de la toma:
> preguntas SI/NO, y regiones aproximadas donde mirar de cerca. 2) Este script responde el checklist en TODA la linea de tiempo con Qwen3-VL 32B
> (llama.cpp, propio, trabajo/_tools) y, como segunda opinion, con el 8B; 3) el CODIGO convierte las respuestas en eventos con intervalo e
> incertidumbre; 4) solo los intervalos inciertos generan una tira densa de fotogramas para que Claude mire. Salida: CLIPS/mapa/<T>.timeline.txt (+ .json).
> 
> Lo que aporta frente a describir en abierto (medido en T21): preguntas cerradas ~10x mas rapidas; cada pregunta en 3 formulaciones (una invertida) con
> votacion contra el sesgo de las palabras; RECORTES a resolucion nativa de la region que senala Claude (el modelo no localiza bien la mano por si
> mismo); ajuste de UN cambio de estado con intervalo (antes con objeto / despues sin objeto) en vez de fiarse de cada fotograma; energia de
> movimiento por region; camara por flujo optico; audio con dos transcripciones; segunda opinion con otro modelo.
> 
> Checklist (CLIPS/mapa/<T>.checklist.json):
> {"personajes": {"hombre": "el hombre de pelo gris y polo negro", "mujer": "la mujer del cardigan beige"},
>  "regiones": {"zona_pesa": {"x": [0.40, 0.90], "y": [0.38, 0.72], "t": [0, 3.0]}},          # fracciones del cuadro; "t" opcional
>  "preguntas": [{"id": "pesa_en_mano", "tipo": "cambio_unico", "region": "zona_pesa",             # cambio_unico = un estado que cambia UNA vez
> …

Paquetes de terceros: PIL, cv2, numpy · Variables de entorno: ninguna · 455 líneas

### `construir_jobs.py`

> Mesa de prompts - construye un jobs.json para gemini_run.py desde los documentos de la mesa.
> 
> El prompt final es exactamente el que muestra la mesa:
>     prompt_es + "\n\nConsideraciones: <texto>" (si hay) + "\n\n- <aditivo>" por cada aditivo activo.
> 
> Entrada: carpeta de la mesa descargada con ArtifactData (out_dir):
>     <mesa>/items/<id>.json y <mesa>/config/aditivos.json
> y un fichero de especificacion con los trabajos:
>     [{"id": "gerardo", "key": "hoja_gerardo", "out": "CAST/gerardo_sheet_v1.png",
>       "refs": ["CAST/gerardo_front.png"], "aspect_ratio": "16:9", "image_size": "2K",
>       "sin_aditivos": []}]
> "sin_aditivos" lista ids de aditivos que NO se envian (los que contradicen el prompt); se avisa por pantalla.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\construir_jobs.py --mesa _mesa --spec spec.json --out jobs.json
> 
> …

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 75 líneas

### `describir_toma.py`

> Mesa de prompts - FICHA DE UNA TOMA: modelo de vision LOCAL (Qwen3-VL via llama.cpp) + MEDIDAS por codigo + transcripcion local. Local de Anton: no se commitea.
> 
> Un modelo chico falla si se le pide todo junto (repite frases, dice «sin cambio» por defecto), asi que cada cosa va por el camino fiable:
>   - MODELO, fotograma a fotograma e independiente (JSON): posicion, mirada, boca, manos, objeto, postura, expresion, fondo, encuadre.
>   - CODIGO (determinista, no se le pregunta al modelo):
>       * CAMARA: flujo optico entre fotogramas (OpenCV) -> fija / se mueve, hacia donde y cuanto, por tramos.
>       * REGISTRO DE CAMBIOS: de las observaciones por fotograma, solo lo que cambia (mirada, manos, objeto, postura, posicion, boca).
>       * DIALOGO: dos transcripciones con tiempos, Whisper local (large-v3-turbo, CPU) y, con --eleven, ElevenLabs STT (centimos, cache);
>         diferencias entre fuentes; y QUIEN habla = boca abierta en los fotogramas con voz.
>   - MODELO, sintesis corta (solo texto): accion por tramos de <=1,5 s, emocion y DUDAS, a partir del registro y de las medidas.
> Resultado: CLIPS/mapa/<T>.ficha.txt (+ pasos intermedios en <T>.ficha_pasos.json). Es un BORRADOR para Claude: se contrasta con su propio analisis
> del mapa de acciones (mapa_acciones.py) y lo que no cuadre o quede en DUDAS se le pregunta a Anton. llama-server se abre solo y se cierra al terminar.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>   python <repo>\herramientas\artefactos\mesa_de_prompts\describir_toma.py T21 T04 [--eleven] [--idioma en] [--extra "contexto"]
> Modelo, llama.cpp y Whisper PROPIOS de este flujo, en trabajo\_tools\ (fuera de git), independientes de los modelos que Anton usa para otras cosas:
> …

Paquetes de terceros: PIL, cv2, numpy, whisper · Variables de entorno: LLAMACPP_DIR, QWENVL_GGUF, QWENVL_MMPROJ, WHISPER_PT · 668 líneas

### `detectar_cortes.py`

> Mesa de prompts - detecta los cortes de plano de un video y escribe cortes_premiere.json
> ({"inicios": [0.0, t2, ...], "fin": duracion}) + el primer fotograma de cada plano en STILLS/inicios/T<nn>.png (y .jpg).
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\detectar_cortes.py --video REF\V623_Reference.mp4 [--umbral 0.25] [--offset 0.08]
> Sin dependencias (solo ffmpeg/ffprobe en el PATH). Revisa el resultado con una hoja de contactos: los cortes falsos (zoom,
> movimiento fuerte) se descartan editando cortes_premiere.json.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 56 líneas

### `empaquetar_mesa.py`

> Mesa de prompts - EMPAQUETA todo lo necesario para llevar la mesa a otra PC (sin los modelos ni los binarios, que se descargan: ver MANIFIESTO.json).
> Local de Anton: no se commitea.
> 
> Uso:  python <repo>\herramientas\artefactos\mesa_de_prompts\empaquetar_mesa.py [--salida carpeta] [--con-proyecto trabajo\videos\V565]
> Crea mesa_portable_<fecha>.zip con:
>   - herramientas/**                  (scripts, docs, la pagina de la mesa, plantilla_proyecto/; sin __pycache__ ni _salidas)
>   - trabajo/_tools/fonts/**          (fuentes pequenas, si existen)
>   - MANIFIESTO.json                  (lo externo que hay que descargar, con tamanos, mas variables y paquetes)
>   - LEEME_PORTABLE.txt               (los pasos de instalacion en 8 lineas)
> --con-proyecto anade la CONFIGURACION y las tarjetas de ese proyecto (_mesa_local/config y items; no los medios) por si se quiere continuar alli.
> Lo que NO va (por tamano o licencia): modelos Qwen3-VL y Whisper (~27 GB), llama.cpp (~680 MB), ComfyUI y sus modelos, claves (.env, variables de usuario).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 71 líneas

### `generar_pdf.py`

> Mesa de prompts - genera el PDF «La mesa de prompts» (docs/La_mesa_de_prompts.pdf) a partir de los documentos y los datos reales. Local de Anton: no se commitea.
> 
> Uso:  python <repo>\herramientas\artefactos\mesa_de_prompts\generar_pdf.py [--desenfocar-originales]
> Necesita: matplotlib, markdown y playwright con Chrome instalado (canal «chrome»). Lee docs/ejemplos, docs/figuras, docs/linea_base_V565.json, docs/04_HERRAMIENTAS.md y docs/06_REGLAS_CLAVE.md.
> --desenfocar-originales desenfoca los fotogramas del anuncio ORIGINAL de terceros (mapa de acciones y tira densa) por si el PDF sale del equipo.
> El texto principal esta en este fichero (PLANTILLA): para cambiarlo, editarlo aqui y volver a lanzar.

Paquetes de terceros: PIL, fitz, markdown, matplotlib, playwright · Variables de entorno: ninguna · 456 líneas

### `generar_referencia_herramientas.py`

> Mesa de prompts - genera docs/referencia_herramientas.md: la referencia de TODAS las herramientas (uso, entradas, salidas, dependencias) a partir de sus docstrings.
> Asi la documentacion no se desactualiza: cuando se anade o cambia una herramienta, se vuelve a lanzar.
> 
> Uso (desde cualquier carpeta):  python <repo>\herramientas\artefactos\mesa_de_prompts\generar_referencia_herramientas.py
> Recorre herramientas/**/*.py (menos _archivo y __pycache__) y .claude/skills/drama-ad-machine/scripts/*.py.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 55 líneas

### `generar_seedance.py`

> Mesa de prompts - genera UNA toma de video con Seedance 2.5 Pro por Magnific y la registra en la tarjeta (via 'seedance').
> La lanza Claude a mano (no hay lanzador automatico): cuando Anton pulsa «Pedir a Claude: Seedance» en una tarjeta, la tarjeta queda con `pedido_motor: seedance` y Claude la genera con esto.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>   python <repo>\herramientas\artefactos\mesa_de_prompts\generar_seedance.py V_T04 [--res 720p|1080p|480p] [--duracion 9] [--prompt-archivo ruta.txt] [--refs a.png,b.png,c.png]
> Sin --prompt-archivo usa el prompt_es de la tarjeta; sin --refs usa las refs de la tarjeta (primera = frame inicial; Seedance las cita como @Image1.. en el orden dado).
> Genera con `node seedance.mjs` (skill ia-drama; endpoint /v1/ai/video/seedance-2-5-pro-<res>; clave MAGNIFIC_API_KEY del .env, nunca se imprime), baja el MP4 a TAKES/<T>_sd_v<N>.mp4,
> saca los tiempos de palabra (palabras_toma.py), y anade el resultado a la tarjeta (via seedance, estado pendiente) por la API de la mesa.
> Coste de referencia medido el 19 oct 2026: 1080p = 8.105 creditos por clip de 10 s (~$0,97/s); 720p y 480p cuestan menos. La API no devuelve el coste: se estima por segundo.

Paquetes de terceros: ninguno · Variables de entorno: MAGNIFIC_API_KEY · 139 líneas

### `generar_tomas.py`

> Mesa de prompts - GENERADOR MANUAL de tomas de video (fase 8).
> 
> Lo lanza Claude a mano, una tanda cada vez; no hay proceso vigilando ni boton en la mesa (Anton quito el lanzador automatico el 24 nov 2026).
> Genera con Omni (API, 360p) las tarjetas V_T## indicadas EN ESE ORDEN, de 2 en 2, pasa el QC (qc.py) y registra cada clip como resultado nuevo
> (pendiente de la aprobacion de Anton). Se detiene al llegar al tope diario de peticiones (cuota de Omni 1.2 Tier 1 = 40) o de gasto. Sin reintentos.
> Solo genera tarjetas con estado «aprobado» y ruta api360. Una tarjeta ya generada con el mismo prompt (huella) se salta, salvo --rehacer.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>   python <repo>\herramientas\artefactos\mesa_de_prompts\generar_tomas.py --ids V_T05,V_T06 [--rehacer] [--tope 40] [--tope-usd 15] [--concurrencia 2]
> Las claves se leen de .env (Gemini) y de la variable de usuario ELEVENLABS_API_KEY al usarlas; nunca se imprimen.

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 220 líneas

### `hoja_resultados.py`

> Mesa de prompts - hojas de contacto original | resultado para revisar un lote de imagenes de golpe.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\hoja_resultados.py --spec spec_lote1.json --out TOMAS/hojas_lote1 [--por-hoja 6]
> Para cada entrada del spec cuyo fichero de salida existe, pega el primer ref (el original, volteado si procede) a la izquierda
> y el resultado a la derecha, con el nombre de la toma. Escribe <out>_<k>.jpg.

Paquetes de terceros: PIL · Variables de entorno: ninguna · 42 líneas

### `jobs_desde_mesa.py`

> Mesa de prompts - construye un jobs.json de gemini_run.py desde las tarjetas de UNA FASE de la mesa local, con el prompt tal cual
> esta ahora en la tarjeta (prompt_es + "Consideraciones: ..." si hay) y sus refs en orden.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\jobs_desde_mesa.py --fase swapA --destino "TOMAS/SWAP/{t}_swap_v{v}.png" --v 1 \
>            [--solo T01 T05] [--salida jobs_swap.json] [--aspect 9:16] [--size 2K]
> `{t}` = titulo corto de la tarjeta (T01...) sacado del id (S_T01 -> T01). Las rutas de las refs son relativas al proyecto o a
> _mesa_local/media. Las salidas van relativas a la raiz del repo (donde esta .env), como pide gemini_run.py.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 51 líneas

### `jobs_limpiar_planos.py`

> Mesa de prompts - arma un jobs.json de gemini_run.py para LIMPIAR el primer fotograma de cada plano
> (quitar subtitulos, rotulos y etiquetas quemadas) con Nano Banana 2.1.
> 
> Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json y STILLS/inicios/T<nn>.png):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\jobs_limpiar_planos.py [--solo 1 2 5] [--v 1] [--prompt "..."]
>     cd <repo> ; python .claude\skills\drama-ad-machine\scripts\gemini_run.py --jobs trabajo\videos\<Vxx>\jobs_limpios.json
> Salida: TOMAS/LIMPIOS/T<nn>_limpio_v<v>.png. Las rutas del jobs son relativas a la raiz del repo (donde esta .env).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 44 líneas

### `mapa_acciones.py`

> Mesa de prompts - MAPA DE ACCIONES de una toma.
> 
> Para que Claude entienda cada accion de un corte del original sin gastar tokens en muchos fotogramas sueltos: saca un fotograma cada
> 0,5 s (sin saltos grandes), los pone en una cuadricula con su segundo y, si se pide, las palabras que suenan en cada instante, y lo
> guarda como UNA imagen (6 columnas x 3 filas = 18 fotogramas por hoja; si el corte es largo, varias hojas).
> 
> Uso (desde trabajo/videos/<Vxx>/):
>   python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_acciones.py T21            # CLIPS/orig/T21.mp4 -> CLIPS/mapa/T21_mapa1.jpg ...
>   python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_acciones.py T21 --ini 2 --fin 5 --paso 0.2   # zoom a una accion rapida
>   python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_acciones.py T21 --palabras  # + palabras del audio (ElevenLabs STT, ~centimos)
>   python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_acciones.py T01 T02 T03     # varias tomas
> Opciones: --paso 0.5 (s entre fotogramas) --cols 6 --filas 3 --ancho 240 --clip ruta.mp4 (otro video en vez de CLIPS/orig/<T>.mp4)
> Las palabras se guardan en CLIPS/mapa/<T>.palabras.json (no se vuelve a pagar el STT). La clave se lee del entorno o de la variable
> de usuario ELEVENLABS_API_KEY; nunca se imprime.

Paquetes de terceros: PIL · Variables de entorno: ELEVENLABS_API_KEY · 140 líneas

### `mapa_html.py`

> Mesa de prompts - MAPA DE PLANOS en una pagina HTML, SIN Pillow (solo libreria estandar). Un plano por tarjeta: su fotograma del original, sus tiempos
> y duracion, y las frases (original en ingles + nuestra en español, con quien habla). Sale de cortes_premiere.json, mapa_guion_cortes.json y una carpeta de fotogramas.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_html.py [--carpeta STILLS/inicios] [--patron "T{n:02d}.jpg"] [--titulo "V569 - mapa de planos"] [--salida MAPA_PLANOS_ORIGINAL.html]
> Se ve en http://127.0.0.1:8765/<salida> con la mesa abierta.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 52 líneas

### `mapa_planos.py`

> Mesa de prompts - MAPA DE PLANOS completo: una fila por corte del original con su fotograma original, su frame aprobado, su tipo,
> quien habla y la frase nuestra. Sale de lo que hay en la mesa local (no inventa nada: lo que falta se marca).
> 
> Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json, mapa_guion_cortes.json y _mesa_local/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_planos.py --escenas "1-11:Recamara,12-18:Cafeteria,19-63:Gimnasio,64-70:Restaurante"
> Escribe MAPA_PLANOS.html (se ve en http://127.0.0.1:8765/MAPA_PLANOS.html con la mesa abierta) y mapa_planos.json.
> Miniaturas en _mesa_local/media/thumbs/ (los originales no se tocan).

Paquetes de terceros: PIL · Variables de entorno: ninguna · 283 líneas

### `mapa_simple.py`

> Mesa de prompts - MAPA DE PLANOS en UNA imagen: un fotograma por plano (el de una carpeta), con su numero, sus tiempos y la frase
> en español de ese plano. Sirve para el "mapa limpio" (fotogramas sin rotulos ni subtitulos) y para el "mapa final" (cada personaje en su sitio).
> 
> Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json y mapa_guion_cortes.json):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_simple.py --carpeta TOMAS\LIMPIOS --patron "T{n:02d}_limpio_v1.png" \
>            --titulo "V623 - mapa limpio" --salida MAPA_LIMPIO.jpg [--cols 5] [--ancho 300] [--ingles]
> `--patron` admite {n} (numero de plano). Si un fotograma falta, se marca "sin frame".

Paquetes de terceros: PIL · Variables de entorno: ninguna · 75 líneas

### `mesa_local.py`

> Mesa de prompts LOCAL - utilidades para Claude (editan los .json de _mesa_local/items; la pagina se refresca sola).
> 
> Uso (desde trabajo/videos/<Vxx>/):
>   python <repo>\herramientas\artefactos\mesa_de_prompts\mesa_local.py add --id B_T61 --path TOMAS/B/T61_B_v5.png --version 5 \
>          [--origen prompt|retoque] [--de 4] [--estado pendiente] --prompt "texto enviado"
>   python ...\mesa_local.py set --id B_T61 --json "{\"estado\": \"pendiente\", \"nota_estado\": \"...\"}"
>   python ...\mesa_local.py ver  --id B_T61           (imprime la pieza)
>   python ...\mesa_local.py estados [--fase broll]     (id, estado, resultados y estado de cada uno)
> Las rutas `path` son relativas al proyecto (TOMAS/B/..png) o a _mesa_local/media (res/..png).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 96 líneas

### `pedidos.py`

> Mesa de prompts - lista los PEDIDOS que Anton dejo a Claude con los botones «Pedir a Claude» de las tarjetas de video.
> Uso (desde trabajo/videos/<Vxx>/):  python <repo>\herramientas\artefactos\mesa_de_prompts\pedidos.py
> Imprime una linea por tarjeta con pedido_motor (seedance | omni), su duracion, ruta, estado del prompt y si ya tiene clip. Quien genera es Claude, a mano:
>   seedance -> generar_seedance.py <id>      omni -> generar_tomas.py --ids <id>   (luego se vacia pedido_motor de la tarjeta)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 12 líneas

### `preparar_clips.py`

> Mesa de prompts - prepara, por cada corte del original, lo que necesita la fase de tomas de video:
>   CLIPS/orig/T<nn>.mp4      el corte exacto del original (con su audio; H.264 casi sin perdida)
>   CLIPS/tira/T<nn>.jpg      tira de 6 fotogramas del corte (para que Claude y Anton lo lean de un vistazo)
>   STILLS/finales/T<nn>.png  ultimo fotograma del corte (punto de partida si hace falta un frame final)
> 
> Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json y REF/<video>.mp4):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\preparar_clips.py --video REF\V565_Reference.mp4 [--solo 67 68]

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 53 líneas

### `preparar_manuales.py`

> Mesa de prompts - prepara el kit de cada toma marcada «Manual» (se hace a mano en Flow).
> 
> Uso (desde trabajo/videos/<Vxx>/, con _mesa/items/<id>.json descargados y spec_<fase>.json):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\preparar_manuales.py --mesa _mesa --spec spec_swapA.json \
>         --ids A_T46 A_T47 [--destino TOMAS/MANUAL]
> 
> Por cada id crea <destino>/<titulo>/ con las referencias (las del spec: fotograma original, hojas, paquete),
> el prompt final de la tarjeta en prompt_<titulo>.txt y un LEEME con la regla de la vfinal.
> Si no se pasan --ids, usa los items de la mesa con manual=true.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 51 líneas

### `resultados_a_mesa.py`

> Mesa de prompts - prepara los JSON de resultados para subirlos a la mesa con ArtifactData.
> 
> Para cada trabajo de la especificacion crea <mesa>/res_<id>.json con
>     {"resultados": [<resultados previos del item> + el nuevo]}
> donde el nuevo lleva path publicado, version, origen, estado "pendiente" y el prompt exacto enviado
> (el del jobs.json). Despues se suben con ArtifactData batch/update usando file_path.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\resultados_a_mesa.py --mesa _mesa ^
>         --jobs jobs_hojas.json --spec spec_hojas.json --prefijo hoja --version 1 [--origen prompt] [--de 1]
> 
> El path publicado es res/<prefijo>_<id>_v<version>.png (el fichero se publica con Artifact files).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 45 líneas

### `reunir_aprobadas.py`

> Mesa de prompts - reune en TOMAS/APROBADAS/T<nn>.png todas las imagenes finales de las tomas.
> 
> Fuentes, por toma:
>   1. Manual: TOMAS/MANUAL/<T>/ el fichero cuyo nombre contiene _vfinal (gana siempre sobre la automatica).
>   2. Automatica: el resultado con estado «aprobado» en la mesa (<mesa>/items/<id>.json) -> fichero local
>      TOMAS/A/<T>_A_v<v>.png (o la ruta indicada con --patron).
> Copia (nunca mueve), comprueba que la imagen es 9:16 y de al menos 1080 px de ancho (avisa si no), y escribe
> TOMAS/APROBADAS/origen.json con la fuente de cada toma.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\reunir_aprobadas.py --mesa _mesa [--fase swapA]
>         [--patron "TOMAS/A/{t}_A_v{v}.png"] [--destino TOMAS/APROBADAS]

Paquetes de terceros: PIL · Variables de entorno: ninguna · 71 líneas

### `sembrar_planos.py`

> Mesa de prompts - siembra (o actualiza) las tarjetas de PLANOS LIMPIOS (fase `limpios`) y de PAQUETE EN LOS PLANOS (fase `paqplanos`)
> a partir de lo que hay en disco. Idempotente: puede repetirse; conserva el estado y la nota de cada resultado ya registrado.
> 
> Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json y mapa_guion_cortes.json):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\sembrar_planos.py --paquete 1 5 6 7 8 11 12 13 \
>         --aprobados T08:4 --descartar-v 1 --prompts 1=prompt_paquete.txt 2=prompt_paquete_t08.txt 4=prompt_paquete_t08_v4.txt
> Lee TOMAS/LIMPIOS/T<nn>_limpio_v<v>.png y TOMAS/PAQUETE/T<nn>_paq_v<v>.png. Fotograma original: STILLS/inicios/T<nn>.jpg.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 92 líneas

### `sembrar_toma_video.py`

> Mesa de prompts - siembra la tarjeta de una toma de VIDEO (fase 8) a partir de un spec que escribe Claude (su interpretacion, riesgos y prompt).
> Rellena solo lo mecanico: tiempos, clip original, tira, frame inicial aprobado, ultimo fotograma, texto original (ingles) y nuestro dialogo.
> 
> Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json, mapa_guion_cortes.json y CLIPS/ preparados con preparar_clips.py):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\sembrar_toma_video.py --toma 1 [--forzar]
>     python ...\sembrar_toma_video.py --todas        (siembra todos los specs de _mesa_local/seed_video/ que aun no tengan tarjeta aprobada o con resultados)
> Lee _mesa_local/seed_video/T<nn>.json (campos: escena, quienes, complejidad (simple|media|alta), duracion, ruta, ruta_motivo, refs [[ruta, nota]],
> interpretacion {...}, riesgos, prompt_es, frame_inicial opcional, union opcional [44, 45] para cortes falsos que son un solo plano, extra opcional)
> y escribe _mesa_local/items/V_T<nn>.json. No pisa una tarjeta con resultados o aprobada salvo --forzar.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 80 líneas

### `sembrar_vo.py`

> Mesa de prompts - siembra la pestaña «9 · VO»: una tarjeta por cada frase de voz en off, generada con el PERSONAJE HABLANDO A CAMARA.
> Regla de Anton (30 nov 2026): la VO no se genera «en off» (cambia el timbre); se genera con el personaje a camara, se aprueba en la pestaña VO y,
> al aprobarla, aprobados.py la deja en APROBADOS_1080/<Vxx>_T##_VO.mp4: esa VO va DETRAS de la toma T##; en edicion se usa solo su audio.
> 
> Uso (desde trabajo/videos/<Vxx>/, con la mesa abierta o cerrada):
>   python <repo>\herramientas\artefactos\mesa_de_prompts\sembrar_vo.py --plan _mesa_local\config\vo_plan.json [--plantilla V_T26] [--rehacer]
> 
> Comprobar que ninguna frase «(voz en off)» del guion se queda sin tarjeta:  python sembrar_vo.py --verificar  (tambien se hace al sembrar)
> 
> vo_plan.json:  {"lista": [{"toma": 27, "personaje": "COACH RICARDO", "frase": "texto exacto en español", "detras_de": [27]}, ...]}
>   toma      = numero de toma con el que se nombra el clip (V565_T27_VO.mp4).
>   detras_de = tomas sobre las que suena (informativo, se muestra en la tarjeta).
> La tarjeta se clona de la plantilla (una toma ya aprobada donde ese personaje habla a camara en el mismo encuadre: fotograma inicial, refs, voz).
> Las tarjetas nacen en estado «pendiente»: Anton aprueba el prompt y dice «lanza» (generar_tomas.py --ids V_T27_VO,...). No genera nada ni gasta.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 186 líneas

### `servidor_local.py`

> Mesa de prompts LOCAL (sin la nube de claude.ai: sin limite de tamano, sirve imagenes y VIDEOS en HD).
> 
> Uso (desde trabajo/videos/<Vxx>/, que es la carpeta del proyecto):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\servidor_local.py [--puerto 8765] [--no-abrir]
> Abre http://127.0.0.1:8765 en el navegador.
> 
> Datos:  <proyecto>/_mesa_local/items/<id>.json   (una pieza por fichero, los mismos campos que la mesa antigua)
>         <proyecto>/_mesa_local/config/{aditivos,fases,personajes}.json   ({"lista": [...]})
> Medios: cualquier ruta relativa de una pieza (ref/..., res/..., TOMAS/B/T48_B_v1.png, VIDEOS/x.mp4) se sirve de
>         <proyecto>/_mesa_local/media/<ruta> y, si no esta, de <proyecto>/<ruta>. Con soporte de Range (videos).
> Claude (u otro script) puede editar los .json directamente: la pagina se refresca sola en 2-3 s.
> Solo escucha en 127.0.0.1.

Paquetes de terceros: aprobados, aprobados_imagenes, transcribir_tomas · Variables de entorno: ninguna · 527 líneas

### `transcribir_tomas.py`

> Mesa de prompts - transcribe cada clip generado con TIEMPOS POR PALABRA (ElevenLabs Scribe) y lo compara con el dialogo que DEBIA decir la toma.
> Pedido de Anton (30 nov 2026): si coincide perfecto, el guion de esa toma esta completo; si FALTAN frases se abordan desde la mesa antes de pasar a montaje; si SOBRAN frases
> (alucinaciones de Omni despues de la frase) se ignoran. La verificacion visual (acting, mirada, voz) sigue siendo del director: esto solo mide el audio.
> 
> Que guarda:
>   <proyecto>/_mesa_local/stt/<item>_v<N>.json   palabras con inicio/fin (para reutilizarlas: montaje, subtitulos, criterios)
>   en cada resultado de la tarjeta, el campo `stt` = {ok, cobertura, frases:[{texto,estado,cob}], faltan:[...], sobran:[...], inicio, fin, ritmo, pausa_max, dur}
>     estado de frase: «ok» (>= 90 % de sus palabras suenan, en orden), «parcial» (50-90 %), «falta» (< 50 %).  ok = todas las frases en «ok».
>     sobran = tramos de 3+ palabras que suenan y no estan en el dialogo (se muestran, NO cuentan como fallo).
> Uso (desde trabajo/videos/<Vxx>/):
>   python <repo>/herramientas/artefactos/mesa_de_prompts/transcribir_tomas.py --todo [--forzar]     transcribe todos los resultados con dialogo que aun no tengan `stt`
>   python .../transcribir_tomas.py --item V_T05                                                     solo esa tarjeta
>   python .../transcribir_tomas.py --recomparar                                                     vuelve a comparar con las transcripciones ya guardadas (sin gastar)
>   python .../transcribir_tomas.py --informe                                                        estado del guion completo contra los clips APROBADOS
> Lo llama el servidor de la mesa al guardar una tarjeta con un resultado nuevo (en segundo plano). Coste: ~0,001 $ por clip de 10 s. Necesita ELEVENLABS_API_KEY en .env.

Paquetes de terceros: aprobados · Variables de entorno: ELEVENLABS_API_KEY, ELEVENLABS_STT_MODEL · 274 líneas

### `validar_specs.py`

> Mesa de prompts - valida los specs de tomas de video (_mesa_local/seed_video/T*.json) ANTES de sembrarlos.
> Comprueba: JSON valido, campos obligatorios, duracion entera 3-15, ruta, <= 6 refs y que existan, frame inicial primero, claves de interpretacion,
> prompt sin etiquetas @ImageN / <FIRST_FRAME>, palabras que rebajan la emocion, y que cada frase de dialogo del corte aparezca en el prompt.
> Uso (desde trabajo/videos/<Vxx>/):  python <repo>\herramientas\artefactos\mesa_de_prompts\validar_specs.py

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 72 líneas

### `ver_cambios.py`

> Mesa de prompts - resume lo que Anton ha cambiado en cada tarjeta respecto al prompt sembrado.
> 
> Uso (desde trabajo/videos/<Vxx>/, con _mesa/actual/items/*.json recien descargados y _mesa/patch/*.json = lo sembrado):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\ver_cambios.py [--base _mesa/patch] [--actual _mesa/actual/items] [--out cambios.txt]
> Para cada tarjeta con algo distinto (prompt, consideraciones, nota, aditivos, estado, manual, notas de resultados)
> escribe el detalle, con las palabras anadidas (+) y quitadas (-) del prompt.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 51 líneas

### `ver_revision.py`

> Mesa de prompts - resume la revision de Anton: estado y nota de cada resultado y de cada prompt.
> 
> Uso (desde trabajo/videos/<Vxx>/, con las tarjetas descargadas en _mesa/rev/items):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\ver_revision.py [--dir _mesa/rev/items] [--out revision.txt]

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 28 líneas

### `verificar_documentacion.py`

> Mesa de prompts - VERIFICA que la documentacion (docs/*.md) no miente: todo script, ejemplo, nota del anexo y documento que se nombra existe, y no hay claves en la carpeta de docs
> ni en las herramientas.
> 
> Uso:  python <repo>\herramientas\artefactos\mesa_de_prompts\verificar_documentacion.py
> Sale con codigo 1 si encuentra algo que no existe o un posible secreto.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 61 líneas

### `verificar_instalacion.py`

> Mesa de prompts - VERIFICA que esta PC tiene todo lo necesario para usar la mesa y el sistema local de analisis. No instala ni descarga nada; dice que hay, que falta y como arreglarlo.
> Nunca imprime el valor de una clave: solo si esta definida.
> 
> Uso:  python <repo>\herramientas\artefactos\mesa_de_prompts\verificar_instalacion.py [--proyecto trabajo\videos\V565]
> Sale con codigo 0 si no falta nada OBLIGATORIO. Ver docs/05_INSTALAR_EN_OTRA_PC.md.

Paquetes de terceros: ninguno · Variables de entorno: COMFY_API · 125 líneas


## herramientas/audio

### `aislar_voz.py`

> Quita ruido y voces de fondo del audio de un clip (ElevenLabs Voice Isolator) y lo vuelve a pegar SIN tocar el vídeo (-c:v copy).
> Uso (desde trabajo/videos/<Vxx>/):  python <repo>\herramientas\audio\aislar_voz.py TOMAS\OMNI\A_v3.mp4 [--salida TOMAS\OMNI\A_v3_limpio.mp4]
> Por defecto escribe <clip>_limpio.mp4 al lado; el original no se toca. Deja el wav aislado junto al clip (<clip>_voz.wav).
> Envia el audio del clip a ElevenLabs (cuesta creditos de la cuenta, por minuto de audio). La clave ELEVENLABS_API_KEY se lee del entorno o de la
> variable de usuario de Windows; nunca se imprime.

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 38 líneas

### `alinear_musica.py`

> Quita tramos de un wav (los cortes que tiene la secuencia respecto al video original) para que la musica quede alineada con el timeline.
> uso (con el entorno de demucs): trabajo/_tools/venv_demucs/Scripts/python.exe herramientas/audio/alinear_musica.py <entrada.wav> <salida.wav> --quitar=70-72[,desde-hasta ...]
> Los tiempos son del original, en segundos. En cada union se aplica un fundido cruzado corto (20 ms) para que no haga clic.
> Imprime tambien el nivel medio por tramos de 20 s del resultado, para ver si la musica es continua.

Paquetes de terceros: numpy, soundfile · Variables de entorno: ninguna · 28 líneas

### `palabras_toma.py`

> Muestra las palabras de un clip con sus tiempos (ElevenLabs STT del qc.py de drama-ad-machine).
> Uso (desde trabajo/videos/<Vxx>/):  python <repo>\herramientas\audio\palabras_toma.py TAKES\T02_v1.mp4 [otro.mp4 ...]
> Imprime una linea por palabra (inicio-fin en s), la duracion del clip y los huecos (pausas) entre palabras mayores de 0,35 s.
> La clave ELEVENLABS_API_KEY se lee del entorno o de la variable de usuario de Windows; nunca se imprime.

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 28 líneas

### `separar_musica.py`

> Aisla la MUSICA del audio de un video de referencia: quita voces y efectos (SFX).
> uso (desde la raiz del repo, con el entorno de demucs): trabajo/_tools/venv_demucs/Scripts/python.exe herramientas/audio/separar_musica.py <video_o_audio> <carpeta_salida> [--margen=4]
> Entorno: se crea con herramientas/audio/instalar_demucs.ps1 (demucs, librosa, soundfile, torch; aparte del Python del sistema y del de ComfyUI).
> Pasos: 1) extrae el audio a wav 44,1 kHz estereo; 2) demucs htdemucs (API, sin torchaudio) separa voces / resto;
> 3) del resto (musica + efectos) se queda la parte armonica con librosa HPSS (margen percusivo --margen, por defecto 4): golpes, pasos, cubiertos y chasquidos van fuera.
> Salida en <carpeta_salida>: audio.wav, vocals.wav, no_vocals.wav (musica + efectos), musica.wav (solo musica) y efectos.wav (lo que se quito del resto, para revisar).
> Limite: la separacion no es perfecta. Un efecto tonal o una risa pueden quedar en la musica, y las notas percusivas de la musica (bombo, palmas) pueden irse a efectos.

Paquetes de terceros: demucs, librosa, numpy, soundfile, torch · Variables de entorno: ninguna · 49 líneas

### `unir_trozos.py`

> Une trozos de audio de varios clips en un solo fichero (p. ej. una referencia de voz para ElevenLabs).
> Uso (desde trabajo/videos/<Vxx>/):
>   python <repo>\herramientas\audio\unir_trozos.py SALIDA_SIN_EXTENSION "TAKES/T08_v2.mp4:0.70-1.90" "TAKES/T09_v2.mp4:0.48-2.10" ... [--pausa 0.2]
> Cada trozo es  ruta:inicio-fin  (segundos). Salida: <SALIDA>.wav (44,1 kHz mono, sin comprimir) y <SALIDA>.mp3 (192 kb/s); entre trozos se mete una pausa corta
> (--pausa, 0,2 s por defecto) con fundido de 15 ms en cada corte para que no suene a clic. Imprime la duracion total. Los tiempos de palabra salen de palabras_toma.py.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 33 líneas


## herramientas/color

### `color_nucleo.py`

> Nucleo del igualado de color. Todo el ajuste de una escena y de cada plano es una FUNCION DE COLOR (Lab -> Lab), asi que se puede
> hornear en una LUT 3D (.cube) y aplicar igual a una imagen, a un clip de video con ffmpeg (lut3d) o en Premiere (Lumetri, Look/LUT).
> 
> Piezas:
>   peso_piel(lab)            pertenencia suave a "piel" segun color (tono, croma, luminosidad); sirve para no cambiar el tono de piel
>   ajustar_escena(gens, refs) ajusta el color de las imagenes generadas de una escena al de sus fotogramas de referencia
>                              modo "curvas" (por canal) o "transporte" (transferencia de distribucion 3D, copia mejor la paleta)
>   residuo(f, gen, ref)       desplazamiento por plano hacia SU fotograma de referencia (luminosidad y color medio sin piel)
>   lut_desde(f, d, K)         LUT 33x33x33 de la funcion escena + residuo
>   aplicar_lut(rgb, lut)      aplica la LUT a una imagen (interpolacion trilineal)
>   exportar_cube(lut, ruta)   escribe el .cube

Paquetes de terceros: PIL, numpy, scipy, skimage · Variables de entorno: ninguna · 181 líneas

### `escenas_desde_mapa.py`

> Agrupa los planos de un MAPA_PLANOS.json por escenario (campo "escenario") y escribe escenas.json para igualar_color.py.
> uso: python escenas_desde_mapa.py MAPA_PLANOS.json > escenas.json
> Los ids son los nombres de fichero de cada plano: clip0001 ... clip0133, clip134a, clip134b, clip135a, clip135b, clip136
> (los mismos nombres que REFERENCIA/frames/ y que deben llevar las imagenes generadas).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 14 líneas

### `igualar_color.py`

> Igualar el COLOR de las imagenes generadas de un video con el de la referencia (el original), por escena y por plano. PASO FIJO de todos
> los videos (regla de Anton, 18 nov 2026): al terminar las imagenes de escenas, el color se iguala entre planos y cada plano recibe un
> arreglo similar al de su fotograma original.
> 
> Pipeline (version 2; sale de los scripts de V462 y se mide con medir_color.py):
>   1. FUNCION DE ESCENA: una sola transformacion de color por escena (todas las imagenes de la escena reciben la misma), ajustada entre el conjunto
>      de imagenes generadas y el de fotogramas de referencia de esa escena. --modo curvas (por canal Lab) o --modo transporte (3D, copia mejor la paleta).
>   2. PIEL PROTEGIDA: el tono de piel casi no cambia (los personajes generados no tienen el tono de los actores del original); la luminosidad si.
>   3. RESIDUO POR PLANO: desplazamiento hacia SU fotograma de referencia (luminosidad y color medio sin piel). Por defecto 1.0 y siempre: es lo que
>      quita los saltos de color entre planos consecutivos.
>   4. RODILLA: si el ajuste quema luces, se comprimen (solo imagenes).
>   Todo (1-3) es una funcion de color pura, asi que con --lut se exporta una LUT 3D .cube por plano y por escena para aplicar a los CLIPS de
>   video (ffmpeg -vf lut3d=file.cube) o en Premiere (Lumetri > Look / Creative > LUT).
> No toca contornos, no afila, no mete grano.
> 
> uso (desde la carpeta del proyecto):
> …

Paquetes de terceros: PIL, color_nucleo, numpy, pbb, skimage · Variables de entorno: ninguna · 113 líneas

### `igualar_neutros.py`

> Igualar el BALANCE DE BLANCOS de un plano con el de sus vecinos (segundo paso del color: despues de igualar cada plano a su original con
> igualar_color.py, se retoca el plano que desentona para que case con los planos de su lado).
> 
> Mide el color medio de los NEUTROS (pixeles claros y de poca croma: escritorios, separadores, paredes blancas) de las imagenes de referencia y
> del plano, y desplaza a*/b* (Lab) del plano la diferencia, con un tope. Los neutros se mueven del todo; los colores saturados (piel, madera,
> rojo de las pantallas) solo en parte, para que no cambien de tono. No toca la luminosidad, ni los contornos, ni mete grano.
> 
> uso (desde la carpeta del proyecto):
>   python igualar_neutros.py --imagen T13.png --vecinos T11.png T12.png --salida T13_vecinos.png [--tope 8] [--protege 0.35]
> Imprime a*/b* medios de los neutros antes y despues.

Paquetes de terceros: PIL, numpy, skimage · Variables de entorno: ninguna · 68 líneas

### `medir_color.py`

> Mide cuanto se parece el color de un conjunto de imagenes al de la referencia y si hay SALTOS de color entre planos consecutivos.
> Metricas (todas en Lab):
>   paleta        distancia entre las paletas (k-means de 6 colores) de cada plano y de su fotograma de referencia (menos = mas parecido)
>   media         distancia entre el color medio del plano y el de su referencia
>   salto         diferencia de color medio entre planos consecutivos; "error de salto" = |salto de la imagen - salto de la referencia|
>                 (0 = la imagen cambia de un plano al siguiente igual que el original; es lo que se ve como "salto de color")
> uso: python medir_color.py --referencias DIR --escenas escenas.json --conjunto NOMBRE=DIR [--conjunto OTRO=DIR ...] [--sufijo-ref ""]
>   escenas.json = {"ESCENA": ["id1","id2",...]} (el orden de los ids es el orden del montaje)
> Salida: tabla por conjunto (media sobre todas las escenas) y <proyecto>/_salidas/color_medidas/medidas.json

Paquetes de terceros: PIL, numpy, pbb, skimage · Variables de entorno: ninguna · 81 líneas

### `medir_vecinos.py`

> Mide, para cada plano de una carpeta, el color medio (a*, b* en Lab) de sus NEUTROS (claros y poco saturados) y de su MADERA/paredes
> calidas (a*>8, b*>12), y lo compara con el mismo plano de la carpeta de referencia (el fotograma original). Sirve para decidir que planos
> desentonan antes de aplicar igualar_neutros.py. No modifica nada.
> 
> uso (desde la carpeta del proyecto):
>   python medir_vecinos.py --dir TOMAS/APROBADAS --ref STILLS/inicios [--prefijo T] [--n 13] [--ext-ref .png]
> Salida: una fila por plano con a*/b* de neutros y madera (plano | original | diferencia).

Paquetes de terceros: PIL, numpy, skimage · Variables de entorno: ninguna · 48 líneas


## herramientas/comfy

### `ver_nodos.py`

> Vuelca la definicion (entradas, opciones, salidas) de nodos de ComfyUI local a un txt, para escribir flujos por API sin abrir la interfaz.
> uso (desde la raiz del repo, con ComfyUI abierto): python herramientas/comfy/ver_nodos.py <salida.txt> <Nodo1> [<Nodo2> ...]
> COMFY_API cambia la direccion (por defecto http://127.0.0.1:8188).

Paquetes de terceros: ninguno · Variables de entorno: COMFY_API · 18 líneas


## herramientas/comparativa

### `comparar_final_vs_referencia.py`

> Comparativa side by side POR CLIP del video final (derecha) contra la referencia/original (izquierda), alineada por tiempo con DTW aunque un lado vaya mas rapido o lento.
> Adaptacion local (Windows) de .claude/skills/comparativa-side-by-side/compare.py (el skill no se toca): rutas por JSON, fuente de Windows, sin pod.
> uso (desde la raiz del repo): python herramientas/comparativa/comparar_final_vs_referencia.py <config.json>
> config.json = {"V": "V561", "ref": "<ruta del original>", "fin": "<ruta del final>", "out": "<carpeta de salida>", "LL": "ORIGINAL", "LR": "FINAL", "scene": 0.3}
> Salida en <out>: clips/<V>_clipNNN.mp4, <V>_comparacion.mp4 (todos unidos, sin audio), <V>_manifest.json y list.txt.
> Cada clip: 1080x1020 a 25 fps (izquierda 540x960 | derecha 540x960 + cabecera de 60 px) con duracion de cada lado y ratio; el lado corto congela su ultimo frame.
> El DTW compara miniaturas: donde el contenido es otro (otros actores, otro b-roll) la pareja puede ser dudosa; mira siempre una hoja de contactos antes de afirmar que encaja.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 177 líneas

### `comparar_planos.py`

> Comparativa side by side PLANO A PLANO de un clon IA Drama: referencia (izquierda, su tramo exacto) | nuestra toma (derecha, entera).
> uso (desde la raiz del repo): python herramientas/comparativa/comparar_planos.py V561 [--tomas=TOMAS_APROBADAS] [--solo=P001-P020] [--prefijo=V561_] [--solo360 [--incluir=P134A,P134B]] [--reanudar] [--panel=540|720|1080] [--out=COMPARATIVA]
> No usa DTW: la pareja es conocida (el MAPA_FINAL da el tramo de la referencia de cada plano). Cada clip: 1080x1020 a 25 fps (cada lado 540x960 + cabecera de 60 px),
> cabecera "Vxx  Pnnn  REF x.xxs  NUESTRA y.yys  xR"; el lado mas corto congela su ultimo frame hasta igualar. Nuestra toma suena en el lado derecho (la referencia va muda para no pisarla).
> Salida en trabajo/videos/<V>/COMPARATIVA/: clips/<plano>.mp4, <V>_comparacion.mp4 (todos unidos), <V>_manifest.json, list.txt. Local con ffmpeg, sin pod.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 84 líneas

### `hoja_comparativa.py`

> Hoja de contactos de una comparativa side by side + resumen de ratios del manifest (clips que van mucho mas rapido o lento que su pareja).
> uso (desde la raiz del repo): python herramientas/comparativa/hoja_comparativa.py <carpeta_comparativa> <V> [--n=12] [--cols=3]
> Salida en la carpeta: <V>_hoja.png (n fotogramas repartidos por el video unido) y <V>_resumen.txt (clips con ratio fuera de 0,7-1,4 y duracion de cada lado).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 22 líneas

### `hoja_puntos.py`

> Hoja de contactos de una comparativa side by side en INSTANTES CONCRETOS del video final (en vez de repartidos por igual).
> uso (desde la raiz del repo): python herramientas/comparativa/hoja_puntos.py <carpeta_comparativa> <V> <t1,t2,...> [--cols=3]
> Los tiempos son segundos del video FINAL; se buscan en el manifest y se extrae ese fotograma del video unido (lado izq = original, der = final).
> Salida: <carpeta>/<V>_puntos.png.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 38 líneas


## herramientas/escalado

### `comparativa_escalado_video.py`

> Side by side EXPORTADO (mp4): toma de Omni tal cual (izquierda, 360p ampliada a 1080 solo para poder ponerla al lado) | escalada con Nomos (derecha).
> uso (desde la raiz del repo): python herramientas/escalado/comparativa_escalado_video.py V561 [--solo=P001-P020] [--crf=16]
> Cada clip: 2160x1920 (dos paneles de 1080x1920) a 25 fps, etiqueta arriba, audio de la toma. Solo planos que en TOMAS_APROBADAS son de 360 px.
> Salida en trabajo/videos/<V>/COMPARATIVA_ESCALADO/: clips/<plano>.mp4 y <V>_omni_vs_nomos.mp4 (todos unidos, en orden de plano).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 32 líneas


## herramientas/escalado/escalador_portable

### `comparar.py`

> Compara varios videos del MISMO clip lado a lado (p. ej. 360p | Comfy | script) con un solo play, fotograma a fotograma y zoom comun.
> Uso:  python comparar.py "360p=ruta\a.mp4" "Comfy=ruta\b.mp4" "Script=ruta\c.mp4" [--puerto 8772] [--no-abrir]
>   Cada argumento es  etiqueta=ruta.  Abre http://127.0.0.1:8772 . Solo libreria estandar; copia los videos a _comparacion/ (con nombre corto).
> En la pagina: espacio = play/pausa, flechas = +-1 fotograma, rueda del raton = zoom, mover el raton = elegir la zona que se amplia en todos.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 117 líneas

### `convertir_modelo.py`

> Convierte el modelo de escalado (.safetensors/.pth de ComfyUI) a ONNX para escalar.py. Solo hace falta una vez.
> Uso:  python convertir_modelo.py <modelo.safetensors> [salida.onnx]
> Necesita:  pip install torch spandrel onnx   (en un entorno aparte; el escalador en si no lo necesita)
> Por defecto escribe modelos/<mismo nombre>.onnx junto a este fichero y comprueba que el ONNX da lo mismo que el original.

Paquetes de terceros: numpy, onnxruntime, spandrel, torch · Variables de entorno: ninguna · 26 líneas

### `escalar.py`

> ESCALADOR PORTABLE 360p/720p -> 1080p (sin ComfyUI, sin CUDA obligatoria: vale para AMD, NVIDIA, Intel y CPU).
> 
> QUE HACE
>   Coge un video vertical (360p, 720p...) y lo deja en 1080x1920 con el mismo metodo que el flujo "upscale basic" de ComfyUI:
>   RECETA IDENTICA al flujo "upscale basic" de ComfyUI: rama A = lanczos directo a 1080 (35 %) + rama B = 2xNomosUni_span_multijpg_ldl (ONNX, modelos/) y lanczos a 1080 (65 %),
>   mezcladas con ImageBlend normal 0,65, mas el grano fino del flujo (casi invisible). Mismo audio y mismos fps. --sin-mezcla / --sin-grano la simplifican.
>   Si el video ya es >= al ancho pedido, se COPIA tal cual (los paquetes, Flow y lo hecho a mano no se reescalan).
> 
> COMO SE USA (cualquier PC con Python 3.9+; la primera vez se prepara solo, tarda 1-3 min y necesita internet para pip)
>   python escalar.py <video.mp4>                    -> <video>_1080.mp4 al lado del original
>   python escalar.py <video.mp4> -o carpeta_salida  -> en otra carpeta, con el nombre original
>   python escalar.py <video.mp4> --ancho 1080       (por defecto 1080; el alto sale de la proporcion, 1080x1920 en 9:16)
>   python escalar.py --probar [video.mp4]           -> sin video: crea una carta de ajuste 360p (barras de colores, NO es una escena); con video: prueba con el tuyo. Crea un video de prueba 360p, lo escala y dice si funciona y a que velocidad
>   python escalar.py --info                         -> dice que aceleradores ve (DirectML / CUDA / CPU) y que ffmpeg usa
>   Opciones: --motor dml|cuda|cpu (forzar; por defecto elige el mejor disponible), --tile 512 (tamano de tesela; 0 = fotograma entero),
>             --crf 14 (calidad del mp4 de salida, menor = mejor), --sin-mezcla, --sin-grano, --estado fichero.json (progreso para otra herramienta).
> …

Paquetes de terceros: PIL, imageio_ffmpeg, numpy, onnxruntime · Variables de entorno: ninguna · 324 líneas

### `servidor_escalador.py`

> Pagina local para probar el escalador: sube un video 360p/720p desde el navegador y lo lleva a 1080.
> Uso:  python servidor_escalador.py [--puerto 8770]   (o ABRIR_ESCALADOR.bat en Windows)  -> abre http://127.0.0.1:8770
> Solo libreria estandar de Python; el trabajo lo hace escalar.py (que prepara su propio .venv la primera vez).
> Carpetas: _web/entrada (lo subido) y _web/salida (lo escalado).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 140 líneas


## herramientas/escalado

### `escalar_comfy.py`

> Escala videos con el flujo 'upscale basic' de ComfyUI local (VHS_LoadVideoPath -> ImageUpscaleWithModelBatched -> ImageScaleBy -> SaveVideoWithPath) y mide el tiempo.
> uso (desde la raiz del repo, con ComfyUI abierto): python herramientas/escalado/escalar_comfy.py <video.mp4> <carpeta_salida> <modelo.safetensors|.pth> <ancho_final> [--nombre=etiqueta  (vacio = --nombre= deja el nombre original)]
>   El segundo paso (ImageScaleBy, lanczos) deja el ancho exacto: factor = ancho_final / (ancho_origen * factor_del_modelo). El factor del modelo sale del nombre (2x.../4x...).
>   Salida: <carpeta_salida>/<etiqueta>_<nombre del video>.mp4 (con el audio del original) y una linea 'TIEMPO <s>' al acabar.
> Se conserva el flujo del repo: per_batch 12, lanczos, float32. COMFY_API cambia la direccion (por defecto http://127.0.0.1:8188).

Paquetes de terceros: ninguno · Variables de entorno: COMFY_API · 50 líneas

### `escalar_finales.py`

> Deja todas las tomas aprobadas en 1080x1920: las de 360p pasan por el escalador portable (herramientas/escalado/escalador_portable/escalar.py: receta de upscale basic, 65 % Nomos + 35 % lanczos + grano; sin ComfyUI); las de 1080 se copian tal cual (los paquetes y lo hecho a mano NO se reescalan).
> uso (desde la raiz del repo): python herramientas/escalado/escalar_finales.py V561 [--saltar=P131]
> Entrada: trabajo/videos/<V>/TOMAS_APROBADAS/<V>_Pnnn.mp4. Salida: trabajo/videos/<V>/FINAL_FINAL_1080/<V>_Pnnn.mp4 + ESCALADO_LOG.txt. Reanudable: salta lo que ya existe.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 32 líneas

### `escalar_mesa.py`

> Escala a 1080p los clips APROBADOS de la mesa de prompts (fase 8) con el ESCALADOR PORTABLE (escalador_portable/escalar.py: receta de upscale basic, 65 % Nomos + 35 % lanczos + grano; sin ComfyUI). Uso (desde trabajo/videos/<Vxx>/):  python <repo>\herramientas\escalado\escalar_mesa.py [--ids V_T05,V_T06] [--rehacer]
> Por cada tarjeta V_T## toma el resultado API 360p APROBADO de mayor version, lo escala a TAKES_1080/T##_vN.mp4 (con su audio) y anota en el resultado el campo
> `escalado` (ruta del 1080p) por la API de la mesa; la tarjeta pasa de «falta escalar a 1080» a «Toma terminada». Los clips que ya son >= 1080 (Flow, paquetes) se copian sin escalar.
> Reanudable: salta lo que ya existe (salvo --rehacer). Una linea por clip, de uno en uno.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 71 líneas

### `escalar_minimax_h3.py`

> Escala videos con el flujo 'upscaler minimax h3' de ComfyUI local (el de Anton, V462): lanczos x2 -> VAE minimax h3 -> MMH3 Ultimate Upscale (upscaler latente 2 MP, 9:16) -> decodifica. Desplegado en formato API.
> uso (desde la raiz del repo, con ComfyUI abierto): python herramientas/escalado/escalar_minimax_h3.py <video.mp4> <carpeta_salida> [--nombre=minimax_h3] [--lanczos=2] [--mp=2] [--denoise=0.25] [--semilla=42]
>   Valores por defecto = los del flujo guardado 'upscaler minimax h3.json'. Salida: <carpeta_salida>/<nombre>_<video>.mp4 con el audio original y una linea 'TIEMPO <s>'.
>   Ojo: el tamano final lo fija ResolutionSelector (9:16, --mp megapixeles, multiplo de 32): con 2 MP sale 1056x1888, no 1080x1920.

Paquetes de terceros: ninguno · Variables de entorno: COMFY_API · 72 líneas

### `escalar_seedvr2.py`

> Escala videos con SeedVR2 7B (por defecto) en ComfyUI local (el flujo de plantilla 'Upscale Video SeedVR2', desplegado en formato API) y mide el tiempo.
> uso (desde la raiz del repo, con ComfyUI abierto): python herramientas/escalado/escalar_seedvr2.py <video.mp4> <carpeta_salida> <factor> [--nombre=etiqueta] [--modelo=seedvr2_7b_fp8_e4m3fn.safetensors] [--denoise=0.55] [--semilla=959948902156062]   (valores por defecto = los del flujo de Anton de V462: 7B fp8, euler/normal, denoise 0.55)
>   factor = multiplicador del tamano (3 = 360p -> 1080p). Salida <carpeta_salida>/<etiqueta>_<nombre>.mp4 con el audio del original y una linea 'TIEMPO <s>'.
>   Pasos: carga el video -> ResizeImage lanczos x factor -> SeedVR2Preprocess -> VAEEncodeTiled -> SeedVR2TemporalChunk -> KSampler (4 pasos, cfg 1, euler/simple) -> TemporalMerge -> VAEDecodeTiled -> SeedVR2PostProcessing.

Paquetes de terceros: ninguno · Variables de entorno: COMFY_API · 58 líneas

### `escalar_wan_lowram.py`

> Escala Y REFINA un clip con el flujo 'escalador low ram' de ComfyUI (4xUltrasharp -> reduccion -> Wan 2.1 T2V 1.3B + CausVid, denoise 0.2, 4 pasos, VAE en teselas) y mide el tiempo.
> uso (desde la raiz del repo, con ComfyUI abierto): python herramientas/escalado/escalar_wan_lowram.py <video.mp4> <carpeta_salida> [--ancho=1080] [--denoise=0.2] [--nombre=etiqueta] [--bloque=65|33|17]
> Sin SkipLayerGuidance: con cfg 1 no actua y falla en este ComfyUI (pide transformer_options de TeaCache).
> Bloques de --bloque frames (4m+1) con 1 de solape; Wan decodifica 4m+1 frames. Wan trabaja con ancho multiplo de 16: se refina a 1072 de ancho y se deja en 1080x1920 con lanczos.
> Necesita en ComfyUI: wan2.1_t2v_1.3B_bf16, umt5-xxl-encoder-Q6_K.gguf, wan_2.1_vae, 4xUltrasharp y models/loras/wanLora/Wan21_CausVid_bidirect2_T2V_1_3B_lora_rank32.safetensors.
> Salida: <carpeta_salida>/<etiqueta>_<nombre>.mp4 (con audio) y una linea 'TIEMPO <s>'. COMFY_API cambia la direccion.

Paquetes de terceros: ninguno · Variables de entorno: COMFY_API · 76 líneas

### `pagina_comparar_escalado.py`

> Pagina local: TOMAS_APROBADAS (tal cual sale de Omni, 360p) contra FINAL_FINAL_1080 (Nomos), plano a plano, a pantalla completa.
> uso (desde la raiz del repo): python herramientas/escalado/pagina_comparar_escalado.py V561
> Salida: trabajo/videos/<V>/COMPARATIVA_ESCALADO/index.html (enlaza los mp4 por ruta relativa, sin copiarlos ni recomprimirlos). Abrirla con Start-Process.
> Solo lista los planos que en TOMAS_APROBADAS son de 360 px de ancho.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 31 líneas


## herramientas/imagen

### `componer_paquete.py`

> Compone el paquete REAL (packshot aprobado) sobre el paquete que salio en una imagen generada, con su misma forma,
> posicion y perspectiva, la mano delante y el enfoque, grano, color y sombras de la escena. El texto del paquete
> queda intacto porque no lo redibuja ningun modelo: es el packshot, deformado con una homografia.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\imagen\componer_paquete.py --base A_v1.png --packshot ENV/paquete_selvia.png \
>         --src TLx TLy TRx TRy BRx BRy BLx BLy --dst TLx TLy TRx TRy BRx BRy BLx BLy --out A_v4.png \
>         [--mano X0 Y0 X1 Y1] [--blur 1.1] [--grano 2.0] [--luz izq|der|arriba] [--debug DIR]
> 
> --src   : las 4 esquinas del cuerpo del paquete en el packshot (TL, TR, BR, BL), medidas con cuadricula.py.
> --dst   : las 4 esquinas del paquete en la imagen base, medidas con cuadricula.py.
> --mano  : recuadro donde pueden estar dedos DELANTE del paquete (se detecta el tono de piel solo ahi y se respeta).

Paquetes de terceros: PIL, cv2, numpy · Variables de entorno: ninguna · 167 líneas

### `cuadricula.py`

> Recorta una zona de una imagen y le dibuja una cuadricula con coordenadas de la imagen completa, para medir
> a ojo las esquinas de un objeto (p. ej. un paquete) antes de ajustarlo con una homografia.
> 
> Uso: python cuadricula.py --img A.png --box X0 Y0 X1 Y1 --paso 50 --out grid.jpg [--zoom 1.5]

Paquetes de terceros: PIL · Variables de entorno: ninguna · 31 líneas

### `ensanchar_zona.py`

> Ensancha (o estrecha) una franja vertical de una imagen en horizontal, con transicion suave arriba y abajo. Sirve para engrosar un brazo o una pierna
> sobre fondo liso sin regenerar nada. Todo lo de fuera de la franja queda igual.
> uso: python ensanchar_zona.py <imagen> <salida> <x0> <x1> <y0> <y1> <ancla_x> <factor> [--suavizado=40]
>   La franja [x0,x1] x [y0,y1] se escala horizontalmente por <factor> tomando <ancla_x> como punto fijo (el lado que no se mueve).
>   factor 1.12 = 12 % mas ancho. Coordenadas en pixeles de la imagen original.

Paquetes de terceros: PIL, cv2, numpy · Variables de entorno: ninguna · 26 líneas

### `integrar_paquete.py`

> Integra un paquete nitido (salida de retoque_paquete_zoom.py) en la escena: iguala enfoque, grano, negro y color
> de la zona que lo rodea, y le anade sombra de contacto, oclusion en los bordes y luz lateral. No toca el diseno
> ni el texto: solo la forma en que se ve (suavizado minimo, grano, tono y sombras).
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\imagen\integrar_paquete.py --base A_v1.png --box X0 Y0 W H --crop-out DIR/K_crop_out.png \
>         --pack X0 Y0 X1 Y1 --out A_v3.png [--feather 40] [--luz izq|der|arriba] [--blur-k 0.85]
> 
> --box   : el mismo recuadro (3:4) que se uso en retoque_paquete_zoom.py crop.
> --pack  : caja del paquete DENTRO del recuadro (px del recorte), mirando la imagen; basta aproximada.
> Mide en la zona sin paquete del recorte original: la nitidez (energia de alta frecuencia), el ruido (grano), el
> punto negro y el color medio, y los aplica al paquete nuevo. Imprime los valores medidos.

Paquetes de terceros: PIL, cv2, numpy · Variables de entorno: ninguna · 128 líneas

### `retoque_paquete_zoom.py`

> Retoque del paquete por zoom (V565 T46 y siguientes): el paquete ocupa poco del cuadro y NB 2.1 destroza su
> texto pequeno; recortando solo la zona del paquete, NB lo rehace con mas resolucion efectiva y se pega de vuelta
> con borde suave (todo lo demas queda intacto).
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\imagen\retoque_paquete_zoom.py crop  --img A.png --box X0 Y0 W H --paquete ENV/paquete_selvia.png --prompt-file p.txt --out-dir DIR --key K
>         -> DIR/K_crop.png y DIR/K_jobs.json (3:4, 2K, refs: recorte + paquete). El recorte debe ser 3:4 (W:H = 3:4).
>     (lanzar gemini_run.py --jobs DIR/K_jobs.json --env <.env>; produce DIR/K_crop_out.png)
>     python <repo>\herramientas\imagen\retoque_paquete_zoom.py paste --img A.png --box X0 Y0 W H --crop-out DIR/K_crop_out.png --out B.png [--feather 28]
> 
> Los parametros de caja salen de mirar la imagen: el recuadro debe dejar unos 15 % de margen alrededor del paquete.

Paquetes de terceros: PIL · Variables de entorno: ninguna · 63 líneas

### `transferir_iluminacion.py`

> Transfiere la iluminacion (luminosidad, contraste y tono de color) de una imagen de referencia a otra SIN tocar la composicion:
> igualacion de histograma en L (Lab) y de media/desviacion en a y b. Sirve cuando un modelo de imagen copia la escena de la referencia
> en vez de solo su luz (V565 T67).
> 
> Uso: python transferir_iluminacion.py --img A.png --ref R1.png [--ref R2.png ...] --out B.png [--fuerza-l 1.0] [--fuerza-ab 0.8] [--mezcla 1.0]
> Con varias referencias usa la union de sus pixeles como objetivo. --mezcla < 1 mezcla el resultado con la imagen original.

Paquetes de terceros: PIL, cv2, numpy · Variables de entorno: ninguna · 49 líneas


## herramientas/mapa-planos

### `construir_mapa.py`

> Construye el MAPA DE PLANOS de un clon IA Drama (lanzar desde la carpeta del proyecto: necesita REFERENCIA/fichas/FICHAS_*.json y REFERENCIA/frames/). Antes: V561. Construye desde las fichas: tomas, duracion, habla estimada, mirada, sustituciones, reparto y escenarios.

Paquetes de terceros: pbb · Variables de entorno: ninguna · 84 líneas

### `mapa_final.py`

> MAPA DE PLANOS FINAL de un clon IA Drama: junta el mapa de planos (tomas, tiempos, habla, escenario) con la imagen FINAL aprobada de cada plano (la primera imagen de cada toma de Omni), copia las imagenes a IMAGENES_FINAL/ y genera un mapa visual.
> uso (desde la raiz del repo): python mapa_final.py V561 [carpeta_imagenes_final=IMAGENES/color] [--notas notas.json]
>   notas.json = {"P128": "texto para la animacion", ...} (avisos por plano que pasan al mapa)
> Salida en trabajo/videos/<V>/MAPA_FINAL/: MAPA_FINAL_<V>.json, MAPA_FINAL_<V>.txt (UTF-8 con BOM, CRLF) y MAPA_VISUAL_<n>.png (8x5 planos por pagina).

Paquetes de terceros: PIL · Variables de entorno: ninguna · 48 líneas


## herramientas

### `mesa.py`

> Mesa de prompts - comando unico: instalar, actualizar, comprobar (doctor), crear proyecto y abrir.
> 
> Esta carpeta (`herramientas/`) es un repo de git que vive dentro del repo `creative` (que la ignora). Se llama desde la raiz de `creative`:
> 
>     python herramientas/mesa.py instalar              primera vez: paquetes, modelos, escalador, reglas locales y doctor
>     python herramientas/mesa.py actualizar            git pull + modelos nuevos (y borra los que ya no se usan) + paquetes si cambiaron
>     python herramientas/mesa.py doctor                comprueba Python, ffmpeg, claves, modelos y version (no imprime nunca una clave)
>     python herramientas/mesa.py nuevo V700            crea trabajo/videos/V700 desde la plantilla
>     python herramientas/mesa.py abrir [V700]          arranca la mesa de ese proyecto (o del unico/ultimo que haya)
>     python herramientas/mesa.py version               version instalada y si hay una nueva
> 
> Solo usa la libreria estandar de Python (puede ejecutarse antes de instalar nada). Las claves NO se tocan: cada editor ya las tiene en el .env de su repo `creative`.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 306 líneas


## herramientas/omni

### `generar_vo_omni.py`

> Genera la voz en off de una narradora como tomas de Omni: ella dice cada frase a cámara con acting y luego en edicion se usa solo el audio.
> uso (desde la raiz del repo): python herramientas/omni/generar_vo_omni.py V561 <lineas.json> <primer_fotograma.png> [--res=360p] [--concurrencia=3] [--saltar=L04] [--solo=L01,L02]
> lineas.json = [{"id":"L01","texto":"...","emocion_en":"quiet and tired, ...","dur":4}, ...]  (dur en s, minimo 3, maximo 15)
> Salida: trabajo/videos/<V>/VOICE/VO_OMNI/<id>_omni.mp4 + jobs.json; no reitera: si el fichero existe, lo salta. Misma descripcion de voz en todas las tomas para que el timbre se parezca.
> Despues, STT de cada toma contra el texto y extraer el audio con ffmpeg.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 49 líneas

### `lanzar_tomas.py`

> Lanza las tomas de Omni UNA DETRAS DE OTRA (sin concurrencia), en orden de plano, hasta que se acabe la cuota. No repite ninguna (si el .mp4 existe se salta y un fallo no se reintenta).
> uso (desde la raiz del repo): python lanzar_tomas.py V561 [resolucion=360p] [--saltar P082,P084,...] [--max N]
>   Cada toma usa trabajo/videos/<V>/TOMAS/jobs_<plano>.json con la resolucion cambiada. Para al primer 429 / cuota / facturacion; los fallos de politica se anotan y sigue con la siguiente.
>   Registro en TOMAS/log_lanzamiento.txt (una linea por toma: OK / FAIL politica / FAIL otro / PARADA cuota).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 56 líneas

### `preparar_tomas.py`

> Prepara los prompts de las tomas de Omni (drama-ad-machine + ESTRATEGIA VALIDADA de Lino del 14 nov, V462/FLOW/_ESPEC_estrategia.md) de TODOS los planos de un clon IA Drama.
> uso (desde la raiz del repo): python preparar_tomas.py V561 [primero=1] [ultimo=999]
>   Lee MAPA_FINAL/MAPA_FINAL_<V>.json (imagen final = primer fotograma). Un modelo de Gemini que VE la imagen escribe en ingles personajes (edad, pelo, ropa), anclas y guion de eventos
>   (sin nombres, sin palabras que la politica rechaza, linea de CONTEXTO benigna antes de cada frase citada, sin gestos atados a palabras) y se ensambla el prompt con
>   Duration / Single continuous shot / References / Characters / Place and anchors / Props / Event script / Emotion / Voices / Sound / Consistency.
>   Salida: trabajo/videos/<V>/TOMAS/jobs_<plano>.json, prompts/<plano>.txt y <plano>.expect.txt (frases habladas para qc.py). Cache en TOMAS/_texto.json (borrar para rehacer).

Paquetes de terceros: PIL · Variables de entorno: ninguna · 146 líneas

### `rehacer_lote.py`

> Rehace UNA vez cada toma indicada en un JSON de correcciones (events, emotion, gaze, dur, hablante, camera, ref opcional) y deja la nueva como TOMAS/<plano>.mp4 (la anterior pasa a <plano>_v<n>.mp4).
> uso (desde la raiz del repo): python rehacer_lote.py V561 <correcciones.json> [--res=360p] [--solo P013,P017] [--res-plano P084=1080p,P085=1080p] [--solo-res P084,P085]
>   --solo-res = rehace esas tomas SIN cambiar el prompt (por ejemplo a 1080p). Una toma por vez, sin reintentos; para al primer 429/cuota; los bloqueos por politica se anotan y sigue.
>   Registro en TOMAS/log_correcciones.txt.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 98 líneas

### `rehacer_tomas_v561.py`

> Rehace UNA vez cada toma indicada con un prompt corregido (texto a mano por toma) y deja la nueva como TOMAS/<plano>.mp4 (la anterior pasa a <plano>_v<n>.mp4).
> uso (desde la raiz del repo): python rehacer_tomas_v561.py P005 P009 P012 [--res=360p]
>   Lee TOMAS/prompts/<plano>.txt, cambia las secciones Event script / Emotion / Consistency segun CORRECCIONES de este fichero y lanza una toma por plano con gemini_run.py.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 64 líneas


## herramientas/premiere

### `aplicar_correcciones_srt.py`

> Aplica a un SRT SOLO las correcciones de corte que da el usuario ("Dice: A / B / C" -> "Debe decir: X / Y / Z", cada "/" es un cambio de cue) y no toca nada mas.
> uso (desde la raiz del repo): python herramientas/premiere/aplicar_correcciones_srt.py <config.json>
> config.json = {"srt": "<entrada.srt>", "correcciones": "<correcciones.json>", "salida": "<salida.srt>", "informe": "<informe.txt>"}
> correcciones.json = [{"t": "0:15", "dice": "A / B / C", "debe": "X / Y / Z"}, ...]   (t = minuto aproximado del video, solo para elegir entre grupos repetidos)
> Para cada grupo busca en el SRT los cues consecutivos cuyo texto (sin puntuacion) coincide con "dice", el mas cercano a t. Si lo encuentra los sustituye por los cues de "debe"
> repartiendo los tiempos por palabra dentro del tramo original (el primer cue empieza donde empezaba el primero y el ultimo acaba donde acababa el ultimo).
> Si "dice" no esta pero "debe" ya esta tal cual, lo da por hecho. Los cues que no estan en ningun grupo se copian identicos (tiempos y texto).
> Salida: SRT UTF-8 con BOM y CRLF renumerado, e informe con lo aplicado, lo que ya estaba y lo que no se encontro.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 148 líneas

### `comprobar_segmentacion_srt.py`

> Comprueba un .srt contra la guia de segmentacion de subtitulos por sentido de Anton (conocimiento/formacion/SEGMENTACION-SUBTITULOS.md).
> Uso:  python <repo>\herramientas\premiere\comprobar_segmentacion_srt.py subs.srt [--horizontal]
> Por defecto asume VERTICAL 9:16 (3-6 palabras por cue, max 2 lineas); --horizontal usa 35-42 caracteres por linea y max 2 lineas.
> Avisa de: cue que acaba en articulo / preposicion / conjuncion / auxiliar / pronombre / 'no' / numero (grupo partido con el cue siguiente), la misma comprobacion al final de cada
> linea dentro del cue, >2 lineas, palabras fuera de rango, duracion fuera de 1-6 s, linea de una sola palabra junto a una larga, y cues que empiezan con minuscula tras punto.
> NO modifica el srt: solo informa (el texto y el orden de las palabras no se tocan, solo los cortes). Sale con codigo 1 si hay avisos.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 95 líneas

### `extraer_vo_audio.py`

> Extrae el audio de cada toma de VO de Omni (VOICE/VO_OMNI/Lnn_omni.mp4) a un wav suelto, listo para importar en Premiere.
> uso (desde la raiz del repo): python herramientas/premiere/extraer_vo_audio.py V561
> Salida: trabajo/videos/<V>/VOICE/VO_OMNI_AUDIO/<V>_Lnn_VO.wav (48 kHz, 16 bit, estereo) y VOICE/VO_OMNI_AUDIO/duraciones.json {Lnn: segundos}.
> No toca los mp4 originales.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 22 líneas

### `generar_srt_subs.py`

> Convierte una lista de lineas con tiempos en un .srt de subtitulos cortos (estilo del original: mayusculas, 2-3 palabras por cue, una sola linea), listo para importar en Premiere.
> uso (desde la raiz del repo): python herramientas/premiere/generar_srt_subs.py <lineas.json> <salida.srt> [--palabras=3] [--chars=22]
> lineas.json = [[inicio_s, fin_s, "texto"], ...]  (segundos de la secuencia; el texto es lo que se oye, tal cual)
> Cada linea se parte en trozos de como mucho --palabras palabras y --chars caracteres; el tiempo de la linea se reparte entre los trozos en proporcion a sus caracteres (minimo 0,3 s).
> Si dos lineas se solapan, se recorta el final de la anterior (el SRT de Premiere va en una sola pista). El .srt sale en UTF-8 con BOM y CRLF.
> Los tiempos son orientativos: el editor los corrige a mano en Premiere.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 55 líneas

### `resumir_json.py`

> Resume la estructura de un JSON grande (claves, tipos, longitudes y los primeros elementos) para poder leerlo sin cargarlo entero.
> uso (desde la raiz del repo): python herramientas/premiere/resumir_json.py <entrada.json> <salida.txt> [--prof=4] [--muestras=2]
> Cada lista se muestra con su longitud y sus primeros --muestras elementos; las cadenas largas se cortan a 120 caracteres.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 34 líneas

### `subs_desde_transcripcion.py`

> Genera el SRT de subtitulos de una secuencia juntando (1) la transcripcion exportada de Premiere (voces diegeticas, JSON con segments/words en segundos de la secuencia)
> y (2) la voz en off, con los tiempos por palabra de cada WAV (stt_palabras.py) llevados a la secuencia segun donde esta cada trozo de clip.
> uso (desde la raiz del repo): python herramientas/premiere/subs_desde_transcripcion.py <transcripcion.json> <vo_palabras.json> <vo_clips.json> <salida.srt> [--palabras=3] [--chars=24]
> vo_clips.json = {"nombre.wav": [[inicio_en_secuencia, in_point_en_wav, out_point_en_wav], ...]}  (un trio por cada trozo del clip en la timeline)
> Reglas: donde la voz en off va por encima de una voz diegetica se subtitula SOLO la VO (se descartan las palabras diegeticas que caen dentro del tramo de la VO).
> Los subtitulos siguen al audio, no al guion: solo se corrigen nombres propios mal transcritos (Mari, Lety, Ximena, Rosy, Selvia, tes) y unas pocas palabras claras (lista CORR).
> Regla de conectores: un subtitulo nunca acaba en articulo, preposicion, conjuncion, pronombre atono ni ", y"; esas palabras van con la frase que introducen (ver CONECTORES).
> Salida: SRT en UTF-8 con BOM y CRLF, en mayusculas, de 1 a 3 palabras por cue (4 si hay que arrastrar un conector), con los tiempos de las palabras. Imprime un resumen y las palabras diegeticas descartadas.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 173 líneas

### `subs_karaoke_mov.py`

> Subtitulos KARAOKE animados en un .mov con ALPHA (ProRes 4444) para importar en Premiere sobre la secuencia.
> La palabra que suena se resalta con otro color (solo la actual, como el original) y el resto va en blanco. SIN sombra ni trazo: la sombra se pone en Premiere.
> 
> Uso (desde la raiz del repo):
>     python herramientas\premiere\subs_karaoke_mov.py --cues cues.json --salida salida.mov [--ancho 720 --alto 1280 --fps 24000/1001]
>         [--fuente trabajo\_tools\fonts\ProximaNova-Bold.otf --tam 56 --resalte "#D8AE72" --centro-y 841 --ancho-max 620 --duracion 21.4797745]
> cues.json = {"cues": [{"palabras": [{"t": "Oigan,", "s": 0.0}, {"t": "estas", "s": 0.52}, ...], "fin": 1.08}, ...]}
>   - "s" = segundos en los que EMPIEZA a sonar la palabra (la palabra queda resaltada hasta que empieza la siguiente; la ultima, hasta "fin").
>   - El cue entra con su primera palabra y sale en "fin" (si falta, con el inicio del cue siguiente; el ultimo, en --duracion).
> Sincronia: todos los tiempos se redondean HACIA ADELANTE a la rejilla de fotogramas (los subtitulos nunca aparecen antes que la voz). Si un cue cabe mal en una linea
> se parte en 2 lineas equilibradas. Salida: ProRes 4444 yuva444p10le, Rec.709, mismo tamano y fps que la secuencia (hay que pasarlos iguales), empieza en el segundo 0.

Paquetes de terceros: PIL · Variables de entorno: ninguna · 210 líneas

### `subs_por_sentido.py`

> Genera el SRT de subtitulos de una secuencia desde UNA transcripcion de Premiere (JSON segments/words, voz en off y dialogo juntos) cortando POR SENTIDO.
> Reglas: conocimiento/formacion/SEGMENTACION-SUBTITULOS.md (guia de segmentacion) y la regla del conector (rules/video/subtitulos.md, memoria regla-subtitulos-conectores).
> uso (desde la raiz del repo): python herramientas/premiere/subs_por_sentido.py <config.json>
> config.json = {"transcripcion": "<json de Premiere>", "salida": "<salida.srt>", "informe": "<informe.txt>", "esperado": "<correcciones.json, opcional>"}
> esperado.json = lista de grupos; cada grupo es la lista de cues EXACTOS que debe haber (lo corregido a mano por el usuario). Cada grupo se alinea con las palabras de la
> transcripcion (numeros y cifras se comparan en palabras) y toma sus tiempos; las palabras que el audio no trae se insertan interpolando el tiempo. Lo que no esta en
> ningun grupo se corta con un optimizador por sentido: 2-6 palabras por cue (ideal 3-4), nunca acaba en articulo, numero ni decena+y, evita acabar en conjuncion,
> pronombre atono o preposicion, prefiere cortar tras coma y ANTES de preposicion/conjuncion/que, maximo ~30 caracteres.
> Los subtitulos siguen al audio: solo se corrigen nombres propios, numeros (ver NUMEROS) y unas pocas palabras claras mal transcritas.
> Salida: SRT UTF-8 con BOM y CRLF en mayusculas, un cue por linea; informe con cada grupo fijo, los cues optimizados y los avisos.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 355 líneas

### `volcar_transcripcion.py`

> Vuelca una transcripcion exportada de Premiere (JSON con segments/words) a un txt legible: un segmento por linea con inicio, fin, hablante y texto.
> uso (desde la raiz del repo): python herramientas/premiere/volcar_transcripcion.py <entrada.json> <salida.txt>
> Formato de salida: n | inicio-fin (s, de la secuencia) | hablante (4 ultimos caracteres) | n palabras | texto. Tambien marca con '!' los segmentos que se solapan con el anterior.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 22 líneas


## herramientas/qc

### `guion_vs_audio.py`

> Comprueba que cada linea del guion aprobado aparece en la transcripcion del audio de un export.
> uso (desde la raiz del repo): python herramientas/qc/guion_vs_audio.py <config.json>
> config.json: {"video": "<export.mp4>", "guion": "<GUION.txt>", "out": "<carpeta salida>", "desde_linea": 33}
> - Extrae el audio con ffmpeg, lo transcribe con ElevenLabs scribe_v1 (es, palabras con tiempo; clave en la
>   variable de entorno ELEVENLABS_API_KEY, nunca se imprime) y compara cada linea hablada del guion (RAFA:, MARI (voz en off):...)
>   contra la mejor ventana de palabras de la transcripcion.
> - Salida: <out>/transcripcion_audio.json y <out>/guion_vs_audio.txt (OK / PARCIAL / FALTA por linea, con lo oido y el minuto).

Paquetes de terceros: requests · Variables de entorno: ELEVENLABS_API_KEY · 89 líneas

### `qc_stt_tomas.py`

> QC de voz de todas las tomas: ElevenLabs Speech-to-Text (scribe_v1, espanol) contra la frase esperada (TOMAS/<plano>.expect.txt).
> uso (desde la raiz del repo): python herramientas/qc/qc_stt_tomas.py V561 [--tomas=TOMAS_APROBADAS] [--prefijo=V561_] [--hilos=4]
> Por toma: transcripcion, palabras que faltan, palabras de mas (parloteo inventado), y margen al final (duracion de la toma - fin de la ultima palabra).
> Los numeros en cifras, los nombres mal oidos y las diferencias de formato son 'fuzz': se marcan para escuchar, no para rehacer (regla del skill drama-ad-machine).
> Salida: trabajo/videos/<V>/QC/qc_stt.json y qc_stt.txt. La clave sale de ELEVENLABS_API_KEY (entorno de Windows), nunca se imprime.

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 81 líneas

### `stt_palabras.py`

> STT con tiempos por palabra (ElevenLabs scribe_v1, espanol) de todos los audios de una carpeta; guarda un JSON {fichero: [{text, start, end}]}.
> uso (desde la raiz del repo): python herramientas/qc/stt_palabras.py <carpeta_con_wav_o_mp3> <salida.json>
> Los tiempos son del propio fichero (segundos desde su inicio). La clave sale de ELEVENLABS_API_KEY (entorno de Windows), nunca se imprime.

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 24 líneas

### `stt_una_toma.py`

> STT de UNA toma (ElevenLabs scribe_v1, espanol) contra el texto esperado; escribe el resultado en un txt.
> uso (desde la raiz del repo): python herramientas/qc/stt_una_toma.py <toma.mp4> "<texto esperado>" <salida.txt>
> Imprime en el txt: lo oido, palabras que faltan y que sobran, duracion y fin de la ultima palabra. La clave sale de ELEVENLABS_API_KEY (entorno de Windows), nunca se imprime.

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 31 líneas


## herramientas/referencia

### `hojas_cortes.py`

> Hojas de contacto para VERIFICAR cortes de una referencia: por cada candidato, el fotograma justo antes y justo despues.
> uso (desde la carpeta del proyecto): python hojas_cortes.py <video.mp4> <cortes.json> [--por-hoja=24]
>   cortes.json = {"fps": 24, "candidatos": [segundos, ...]} (la salida de skills/drama-ad-machine/scripts/detectar_cortes.py)
> Salida: <proyecto>/_salidas/referencia/hojas_cortes/hoja_NN.png (cada pareja lleva su numero y su segundo)

Paquetes de terceros: PIL, pbb · Variables de entorno: ninguna · 41 líneas

### `hojas_fichas.py`

> Hojas para FICHAR planos: 4 planos por hoja, 6 fotogramas por plano (de inicio a fin) con el timecode en la cabecera.
> uso (desde la carpeta del proyecto): python hojas_fichas.py <video.mp4> <planos.json> [--fotogramas=6]
>   planos.json = lista de {"n": 1, "inicio": "HH:MM:SS:FF", "fin": "HH:MM:SS:FF"}
> Salida: <proyecto>/_salidas/referencia/hojas_fichas/hoja_<a>-<b>.png

Paquetes de terceros: PIL, pbb · Variables de entorno: ninguna · 37 líneas

### `mapa_visual.py`

> Mapa de planos VISUAL: un fotograma por plano con su numero, timecode de entrada y duracion, en paginas de 8x5.
> uso (desde la carpeta del proyecto): python mapa_visual.py <video.mp4> <planos.json>
>   planos.json = lista de {"n": 1, "inicio": "00:00:00:00", "fin": "00:00:02:01"} (a 24 fps; sale de get_active_sequence de Premiere)
> Salida: <proyecto>/_salidas/referencia/mapa_visual/MAPA_PLANOS_<pagina>_clips<a>-<b>.png

Paquetes de terceros: PIL, pbb · Variables de entorno: ninguna · 36 líneas


## herramientas/revision

### `construir_artefacto.py`

> Prepara la carpeta del ARTEFACTO DE REVISION (check/cruz plano a plano) de un video de IA Drama a partir de su mapa de planos.
> Plantilla: .claude/skills/drama-ad-machine/assets/artefacto-revision/template.html (se deja intacta; aqui se genera la copia del video).
> uso (desde la raiz del repo): python construir_artefacto.py V561 <carpeta_imagenes>[,<otra>...] [--rev=1] [--vers=P019:2,P020:2] [--coleccion=planos_color]
>   Busca trabajo/videos/<V>/<carpeta>/P<nnn>_nb21.png (o _A.png) y las publica como ours/P<nnn>.jpg; la referencia sale de REFERENCIA/frames/clip<nnnn>.png.
>   Salida: trabajo/videos/<V>/artefacto/{index.html, ref/, ours/, manifest.json}. Publicar con Artifact (files = ref/* y ours/*).

Paquetes de terceros: PIL · Variables de entorno: ninguna · 41 líneas

### `construir_artefacto_clips.py`

> Prepara la carpeta del ARTEFACTO DE CLIPS (referencia y nuestro clip lado a lado y sincronizados, con check/cruz) de un clon IA Drama.
> Plantilla: .claude/skills/drama-ad-machine/assets/artefacto-revision/template_clips.html (se deja intacta).
> uso (desde la raiz del repo): python construir_artefacto_clips.py V561 P001-P012 [--coleccion=clips] [--sin=P082,P084] [--vers=P011:2]
>   planos = lista separada por comas y/o rangos (P001-P012,P020). Usa REFERENCIA/<V>_Reference.mp4 (recorta cada plano), TOMAS/<plano>.mp4 (nuestro clip) y MAPA_FINAL/MAPA_FINAL_<V>.json.
>   Salida: trabajo/videos/<V>/artefacto_clips/{index.html, ref/, ours/, manifest.json}. Los dos mp4 de cada plano se recodifican pequenos (360 px de ancho).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 77 líneas


## herramientas/video

### `recodificar_edicion.py`

> Recodifica los clips de una carpeta (p. ej. APROBADOS_1080) a un mp4 comodo para EDITAR en Premiere: GOP corto (un fotograma clave cada 12) y tope de bitrate (por defecto 20 Mb/s).
> Motivo (V565, 30 nov 2026): los clips escalados salian con UN solo fotograma clave por clip y 60-115 Mb/s; Premiere decodificaba desde el segundo 0 en cada corte y la reproduccion iba a tirones aunque el PC estuviera libre.
> 
> Uso (desde la raiz del repo):
>   python herramientas/video/recodificar_edicion.py <carpeta> [--mbps 20] [--gop 12] [--hilos 3] [--sin-guardar]
>   <carpeta> = p. ej. trabajo/videos/V565/APROBADOS_1080
> 
> Que hace con cada .mp4 de la carpeta (no entra en subcarpetas):
>   - codifica a <nombre>.tmp.mp4 con x264 (crf 14, tope --mbps, GOP --gop, audio copiado, mismo tamano, mismos fps, mismos fotogramas);
>   - comprueba que quedan los mismos fotogramas y la misma duracion (+-1 fotograma) y que hay fotogramas clave cada --gop;
>   - mueve el original a <carpeta>_ORIG (no se borra nunca; con --sin-guardar el original se queda donde esta y el nuevo va a <carpeta>_EDIT) y deja el nuevo con el MISMO nombre,
>     para que los proyectos de Premiere que apuntan a la ruta no se enteren.
>   - se salta los clips que ya cumplen (mas de un fotograma clave cada --gop*2 s y bitrate <= --mbps*1,25).
> Es idempotente: se puede relanzar. Cierra Premiere antes (si no, los ficheros estan bloqueados). Coste: solo CPU, 0 $.
> Mejora pendiente para la mesa: llamarlo desde aprobados.py al escalar (ver memoria mesa-pendiente-codificar-aprobados-edicion).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 84 líneas

### `seedance_directo.py`

> Seedance 2.5 Pro (Magnific) SIN mesa de prompts: una toma suelta a partir de un frame inicial y referencias.
> 
> Uso (desde la raiz del repo o cualquier carpeta):
>     python herramientas\video\seedance_directo.py --prompt-archivo p.txt --refs a.png,b.png --salida salida.mp4 [--res 720p] [--duracion 4]
> `--refs`: la primera es el frame inicial; en el prompt se citan como @Image1, @Image2... en ese orden. Las rutas de refs son relativas a donde se lanza.
> Endpoint /v1/ai/video/seedance-2-5-pro-<res>; la clave MAGNIFIC_API_KEY se lee del entorno, de la variable de usuario de Windows o de .env
> (nunca se imprime). La API no devuelve el coste: se estima por segundo (720p ~ $0,55/s, 1080p ~ $0,97/s, 480p ~ $0,30/s) y se dice antes de lanzar.

Paquetes de terceros: ninguno · Variables de entorno: MAGNIFIC_API_KEY · 103 líneas

### `seedance_lote.py`

> Seedance 2.5 Pro por Magnific SIN node (mismo flujo que .claude/skills/ia-drama/scripts/seedance.mjs, en Python). Genera un lote en paralelo.
> Uso (desde la raiz del repo): python herramientas\video\seedance_lote.py <lote.json> [--solo T10]
> lote.json = lista de {key, out, prompt, refs:[png...], resolution:"720p", duration:4}. Las refs se citan en el prompt como @Image1, @Image2...
> Sube cada ref a Magnific (URL temporal), lanza la tarea, espera y baja el mp4 a `out` (si ya existe, lo salta: no se paga dos veces). Sin musica y sin efectos de sonido.
> La clave MAGNIFIC_API_KEY se lee del entorno o de la variable de usuario de Windows; nunca se imprime. Coste estimado ~0,55 $/s a 720p (la API no lo devuelve).

Paquetes de terceros: ninguno · Variables de entorno: MAGNIFIC_API_KEY · 80 líneas

### `seedance_magnific.py`

> Genera UN clip con Seedance 2.5 Pro por Magnific (reference-to-video) sin node: version Python de .claude/skills/ia-drama/scripts/seedance.mjs.
> uso (desde la raiz del repo): python herramientas/video/seedance_magnific.py --prompt-archivo p.txt --refs a.jpg,b.jpg,c.jpg --duracion 15 --res 720p --out ruta/clip.mp4
> Las refs se suben a Magnific (URL publica) y se citan en el prompt como @Image1..@ImageN en el orden dado. No musica, con efectos de sonido, 9:16.
> Clave MAGNIFIC_API_KEY: entorno / variable de usuario de Windows / .env; nunca se imprime. Coste estimado (la API no lo devuelve): 720p ~0,55 USD/s, 1080p ~0,97 USD/s.

Paquetes de terceros: ninguno · Variables de entorno: MAGNIFIC_API_KEY · 60 líneas

### `subs_karaoke_mov.py`

> Subtitulos «karaoke» (la palabra que suena en amarillo, el resto en blanco) en un .mov con TRANSPARENCIA (ProRes 4444 con alfa), para soltar sobre la secuencia en Premiere.
> Estilo copiado del original de V565 (Tavio): 1-4 palabras por cue, una linea centrada en el tercio inferior, letra gruesa (Montserrat ExtraBold), contorno negro,
> la palabra activa en amarillo que va saltando de palabra en palabra. Texto en minusculas (regla de Anton: nunca todo en mayusculas; mayuscula tras punto y en nombres propios).
> 
> Fuente del TEXTO: el guion (guion_texto.txt, lineas «PERSONAJE: frase»); fuente de los TIEMPOS: la transcripcion de la mezcla final con ElevenLabs (JSON con words[start,end]).
> Se alinean palabra a palabra; lo que el guion tiene y NO suena en la mezcla no se subtitula (los subtitulos siguen al audio); si suena otra palabra distinta (p. ej. «barriga» por «panza»)
> se subtitula la que suena. Cifras de dos o mas digitos en numeros (15, 12, 20, 28). Los cortes de cue respetan la guia de segmentacion (conocimiento/formacion/SEGMENTACION-SUBTITULOS.md):
> corte tras punto, coma o pausa larga; un cue no acaba en articulo, preposicion, conjuncion ni pronombre atono (esos se pasan al cue siguiente).
> 
> Uso (desde la raiz del repo):
>   python herramientas/video/subs_karaoke_mov.py --guion trabajo/videos/V565/guion_texto.txt --stt <transcripcion_elevenlabs.json> --salida <carpeta>/V565_subs.mov [--dur 299.3] [--cy 1480] [--prueba 20-40]
>   --prueba A-B  renderiza solo ese tramo en segundos (para revisar el estilo rapido).
> Deja ademas <salida>.ass y <salida>_cues.txt (lista de cues con tiempos, para revisar).
> Coste: solo CPU, 0 $. El peso lo controla el propio ProRes 4444 (fotogramas casi vacios pesan muy poco).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 251 líneas


## herramientas/voz

### `cambiar_voz.py`

> Cambia la VOZ de una toma de Omni con el Voice Changer de ElevenLabs (speech to speech) conservando el tiempo y la entonacion, asi que el labial sigue coincidiendo.
> uso (desde la raiz del repo): python cambiar_voz.py <toma.mp4> <salida_carpeta> alias=voice_id [alias=voice_id ...] [--sin-quitar-ruido]
>   Extrae el audio de la toma, lo pasa por cada voz y vuelve a pegarlo al video original (video copiado sin recodificar). Genera <carpeta>/<toma>_<alias>.mp4 y <alias>.mp3.
>   La clave se lee de ELEVENLABS_API_KEY (variable de entorno). Coste: unos 1000 creditos por minuto de audio (por voz).

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 28 líneas

### `clonar_voz_y_vo.py`

> Clona una voz (ElevenLabs Instant Voice Clone) a partir de muestras de audio y genera una voz en off con acting (eleven_v3).
> uso (desde la raiz del repo):
>   python herramientas/voz/clonar_voz_y_vo.py clonar  <nombre> <muestra1.mp3> [muestra2.mp3 ...]   -> imprime y guarda el voice_id en <carpeta de la primera muestra>/../voice_id.txt
>   python herramientas/voz/clonar_voz_y_vo.py generar <voice_id> <lineas.json> <carpeta_salida> [--tomas=2] [--stability=0.35]
> lineas.json = [{"id": "L01", "texto": "Ya habia decidido que no iba.", "emocion": "[sighs] [softly] [tired, resigned]"}, ...]
>   La "emocion" son etiquetas de audio de eleven_v3 en corchetes; se antepone al texto. Salida: <id>_t1.mp3, <id>_t2.mp3 ...
> La clave se lee de ELEVENLABS_API_KEY (entorno de Windows o variable de entorno); nunca se imprime.

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 62 líneas

### `vo_dialogo.py`

> VO con ElevenLabs Text to Dialogue (eleven_v4): un segmento por frase, misma voz, intro de prueba mexicana primero.
> Prueba varias voces con las mismas frases para elegir.
> 
> Uso (desde cualquier carpeta; las rutas de salida son las que se pasen):
>     python herramientas\voz\vo_dialogo.py --frases hook1.txt --voces "pamela=pmruOMcxgUotq2bYO5Ne,melissa=kjHz50TasdqbpbfK4uaN" \
>         --salida trabajo\videos\V650\VO --prefijo V650_VO_MEX_hook1 [--acting "[excited, fast-paced]"] [--dry] [--sin-intro]
> `--frases`: un .txt UTF-8 con una frase por linea. Escribe <prefijo>_<alias>.mp3 y .inputs.json (lo enviado).
> La clave se lee de la variable de entorno ELEVENLABS_API_KEY (o de .env en la raiz del repo); nunca se imprime.
> La linea de prueba (intro) no va en el video: se recorta del audio final.

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 67 líneas

### `vo_dialogue.py`

> VO con ElevenLabs (Text to Dialogue, eleven_v4): version Python de .claude/skills/voiceover-elevenlabs/scripts/vo_dialogue.mjs (para PCs sin node).
> Mismo metodo: un segmento por frase (. ! ?), mismo voice_id, intro de prueba mexicana al principio, [pause] tras cada frase, settings 0.5/0.75, seed 12345, mp3_44100_128.
> uso (desde la raiz del repo): python herramientas/voz/vo_dialogue.py --voz <alias|voice_id> --in guion.txt --out ruta/V654_VO_MEX.mp3 [--dry] [--sin-intro] [--lang es]
> La clave ELEVENLABS_API_KEY se lee del entorno o de .env en el momento de usarla; nunca se imprime. Voces: .claude/skills/voiceover-elevenlabs/voices.json (la voz la elige siempre el usuario).

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 49 líneas


## .claude/skills/drama-ad-machine/scripts

### `animatica.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 26 líneas

### `assemble.py`

> Normalise, order, concat and loudness-match the takes into MASTER.mp4.
> 
>   python3 assemble.py --takes TAKES/ --cards CARDS/ --order ORDER.txt --out MASTER.mp4
> 
> ORDER.txt is one take key per line, in script order; a line ending in .png or .jpg is
> treated as a card and held for --card-seconds. Blank lines and # comments are ignored.
> 
> Version selection: for key "05b_peer_lore" the highest "_vN" wins, and any file whose
> name starts with REJ_ is ignored. Writes MASTER.mp4 plus EDIT_KIT/ with numbered clips
> and its own ORDER.txt for hand editing.
> 
> Requires: ffmpeg and ffprobe on PATH.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 139 líneas

### `contact_sheet.py`

> Build one labeled contact sheet from stills, for operator review and crowd-shot refs.
> 
>   python3 contact_sheet.py CAST/*.png --out STILLS/cast_sheet.png
>   python3 contact_sheet.py CAST/*.png --cols 4 --tile 340 --out STILLS/cast_sheet.png
>   python3 contact_sheet.py CAST/*.png --labels MARIA,LUIS,DOC --out STILLS/faces.png
> 
> Labels default to each file's stem. Scope this sheet when using it as a video reference:
> a speaker in a tight shot still needs their OWN face reference for that shot.
> 
> Requires: pillow.

Paquetes de terceros: PIL · Variables de entorno: ninguna · 66 líneas

### `detectar_cortes.py`

> Detect shot cuts in a reference video by frame-to-frame difference (more sensitive than ffmpeg scene>0.3).
> 
>   python3 detectar_cortes.py REF.mp4 --out cortes.json [--known cuts.txt]
> 
> ffmpeg decodes every frame at 64x85 gray; numpy measures the mean absolute difference between
> consecutive frames; a CUT is a spike of at least 3 gray levels that is 5x the local median and a local
> maximum. With --known (one time in seconds per line, e.g. from ffmpeg scene>0.3) it lists only the NEW
> candidates. ALWAYS verify the candidates visually (before/after frames): flashes, exposure flicker and
> fast motion also spike. Lesson V458: the scene>0.3 detector missed 19 real cuts out of 158.
> Requires ffmpeg, ffprobe and numpy.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 52 líneas

### `duracion_habla.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 19 líneas

### `gemini_run.py`

> Run a jobs file against the Gemini API: stills with Nano Banana, video with Gemini Omni Flash.
> 
> Replaces kie_run.py (kie.ai + Seedance). Stdlib only. One purpose: turn jobs.json into
> finished files on disk without paying twice for the same job.
> 
>   python3 gemini_run.py --preflight --jobs jobs.json
>   python3 gemini_run.py --jobs jobs.json
>   python3 gemini_run.py --jobs jobs.json --only pilot
>   python3 gemini_run.py --jobs jobs.json --concurrency 4
> 
> Success lines go to stdout (SKIP / SUBMITTED / OK), failures to stderr (FAIL).
> Exit 0 only when every selected job produced its output file.
> 
> Job shape (see assets/jobs.example.json):
>   {"key": "05b_peer_lore", "kind": "video", "out": "TAKES/05b_peer_lore.mp4",
>    "prompt": "...", "refs": ["ENV/porch.png", "CAST/maria_face.png"],
> …

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY, GEMINI_API_KEY, GEMINI_IMAGE_MODEL, GEMINI_VIDEO_MODEL, GOOGLE_API_KEY · 394 líneas

### `jobs_extender.py`

> (sin docstring)

Paquetes de terceros: PIL · Variables de entorno: ninguna · 18 líneas

### `mirada.py`

> Where does the main person look, frame by frame? Independent check with Gemini vision. Stdlib only.
> 
>   python3 mirada.py REF.mp4 --offset 0.0 --dur 2.5 --n 6            # the reference shot
>   python3 mirada.py CLIP.mp4 --dur 3 --n 6                          # our generated clip
>   python3 mirada.py REF.mp4 --offset 0.0 --dur 2.5 --vs CLIP.mp4    # compare both, flag mismatches
> 
> Answers per frame: horizontal (izquierda|derecha|camara = sides of the IMAGE as the viewer sees it) and
> vertical (arriba|abajo|nivel). Lesson V458: a gaze read by eye from one frame was wrong (P001), and the clip
> repeated the mistake. Decide the gaze from this measurement over the WHOLE shot, never from one frame.
> Needs GEMINI_API_KEY (env or .env), ffmpeg, ffprobe. Model: GEMINI_VISION_MODEL (default gemini-3.8-flash).

Paquetes de terceros: ninguno · Variables de entorno: GEMINI_API_KEY, GEMINI_VISION_MODEL, GOOGLE_API_KEY · 88 líneas

### `objeto.py`

> Is an object in the frame, and where? Frame-by-frame check with Gemini vision. Stdlib only.
> 
>   python3 objeto.py CLIP.mp4 --obj "green glass bottle" --fps 8 --dur 3
>   python3 objeto.py CLIP.mp4 --obj "green glass bottle" --gone-by 1.0     # exit 1 if it is seen after 1.0 s
> 
> Per frame: visible (true/false), where (izquierda|centro|derecha|arriba|abajo|fuera) and what the hand holds.
> Why: Omni makes objects reappear after they left the shot (V458 P004: the thrown bottle came back). Decide by
> measurement, not by eye, and pick the take where the object leaves for good. Also prints the first time the object
> is gone for good (`gone_from`), the second to trim the clip at.
> Needs GEMINI_API_KEY (env or .env), ffmpeg. Model: GEMINI_VISION_MODEL (default gemini-3.8-flash).

Paquetes de terceros: ninguno · Variables de entorno: GEMINI_API_KEY, GEMINI_VISION_MODEL · 77 líneas

### `qc.py`

> QC rendered takes: transcript vs expected phrases, plus a frame strip.
> 
>   python3 qc.py TAKES/pilot.mp4 --expect-file TAKES/pilot.expect.txt
>   python3 qc.py TAKES/ --expect-dir TAKES/ --frames 5 --report QC_REPORT.txt
>   python3 qc.py TAKES/ --engine gemini         # force the Gemini alternative
> 
> Transcription engines, in order of preference:
>   1. ElevenLabs Speech-to-Text (Scribe), needs ELEVENLABS_API_KEY  (primary)
>   2. Gemini audio understanding (Google AI Studio), needs GEMINI_API_KEY  (alternative)
> --engine auto (default) tries ElevenLabs and, if it is missing or fails on a take, falls
> back to Gemini for that take. Keys are read from .env.
> 
> Expected-phrase files are one phrase per line - normally the take's spoken lines.
> A MISS is a flag for a human ear, not an instruction to re-roll: transcribers re-spell
> brand names and numerals they have never seen. Re-roll only defects confirmed by eye or ear.
> 
> …

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY, ELEVENLABS_STT_MODEL, GEMINI_API_KEY, GEMINI_STT_MODEL, GOOGLE_API_KEY · 266 líneas

### `sfx.py`

> Realistic sound effects with ElevenLabs Sound Generation (Omni's own effects sound generic). Stdlib only.
> 
>   python3 sfx.py "glass bottle shattering against a wall, loud, close, realistic foley" --dur 1.8 --out smash.mp3
> Needs ELEVENLABS_API_KEY (env or .env). Prompt in English, concrete (material, distance, loudness); no voices.
> Mix the result with unir_voz_sobre_corte.py --sfx FILE:SECONDS (seconds on the final timeline).

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 20 líneas

### `slice_sheet.py`

> Slice a three- or four-panel character reference sheet into individual plates.
> 
> Panel order:
>   3 panels: front-headless | back | bust
>   4 panels: front-headless | back | profile | bust

Paquetes de terceros: PIL · Variables de entorno: ninguna · 39 líneas

### `state.py`

> Read and patch PROJECT.json, the run's execution state. Stdlib only.
> 
> The state is the resume point. A session that has been compacted, killed, or handed
> over reads PROJECT.json instead of re-reading the transcript.
> 
>   python3 state.py init --product "Soursop drops"
>   python3 state.py show
>   python3 state.py show --field takes
>   python3 state.py resume
>   python3 state.py patch '{"stage":"S2","gates":{"script":"approved"}}'
>   python3 state.py note "operator at GATE 1: doctor plays too warm, make him colder"
>   python3 state.py check --stage S5
> 
> Patch semantics: recursive merge. A null value deletes a key. Lists of objects carrying
> a "key" field merge by that key; any other list replaces wholesale.
> 
> …

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 205 líneas

### `tts.py`

> Cast and render ElevenLabs voices. Stdlib only.
> 
>   python3 tts.py search --gender male --age middle_aged --accent american --limit 20
>   python3 tts.py add --owner <public_owner_id> --voice-id <id> --name "PEER"
>   python3 tts.py sample --voice-id <id> --text "Sour... sop. A dropper every morning." --out VOICE/peer_1.mp3
> 
> search prints one line per candidate: voice_id, public_owner_id, name, descriptive,
> cloned_by_count. Pass a sample line containing the script's hard words so pronunciation
> is auditioned, not just timbre.

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 117 líneas

### `unir_voz_sobre_corte.py`

> Join two clips when ONE sentence crosses a cut in the reference (voice over a cut).
> 
> Clip A carries the WHOLE sentence on screen (its own speaker). Clip B is the next shot, generated
> silent but WITH its action and sound effects. The result shows A until --cut (right after the word
> where the reference cuts), then B; A's audio keeps playing to the end of the sentence and B's
> effects/ambience are mixed in AT THE SAME TIME, starting at the cut.
> 
>   python3 unir_voz_sobre_corte.py --a P003B.mp4 --b P004.mp4 --cut 2.78 --b-len 2.0 --a-audio-end 3.71 --out P003B_P004.mp4
> 
> --cut          second in A where the picture cuts to B (end of the word before the cut, from STT timestamps)
> --b-len        seconds of B shown (long enough for B's action to finish)
> --a-audio-end  seconds of A's audio kept (last word end + ~0.15); default = the cut + b-len
> --b-gain       volume of B's sound (default 1.0); --a-gain for A's voice (default 1.0); --sfx FILE:SECONDS adds a realistic effect (repeatable)
> Needs ffmpeg on PATH.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 36 líneas

### `verificar_cobertura.py`

> Verify that no plano is missing: time coverage + file inventory. Stdlib only.
> 
>   python3 verificar_cobertura.py --mapa mapa_planos.json --imagenes 10_imagenes --clips CLIPS_APROBADOS
>   python3 verificar_cobertura.py --mapa mapa_planos.json --imagenes IMG --hasta P020
> 
> Layer 1 (time): the tramos of the map must chain with no gaps or overlaps, start at 0 and
> end at the duration of the reference. A gap here is literally a missing plano.
> Layer 2 (files): every tramo has its image (ID.png|jpg) and, when --clips is given, its clip
> (ID.mp4) that lasts at least as long as the tramo (a clip is trimmed, never stretched).
> Files that match no tramo are reported as extra.
> 
> --hasta Pnnn limits the check to the tramos whose parent plano is <= Pnnn (a pilot).
> Exit code 0 only when nothing is missing, gapped or too short.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 106 líneas

