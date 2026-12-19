# Referencia de herramientas (generada de los docstrings)

Generada el 19/12/2026 08:13 con `generar_referencia_herramientas.py`. No editar a mano: se regenera. Para el mapa por propósito, ver `04_HERRAMIENTAS.md`.


## herramientas/_comun

### `pbb.py`

> Ayudas comunes de las herramientas PBB (Creative). Se importa desde cada herramienta con:
>     sys.path.insert(0, <carpeta herramientas/_comun>); from pbb import PROY, salida
> 
> PROY    = carpeta del proyecto donde se trabaja (por defecto, el directorio actual; se puede fijar con la variable PBB_PROYECTO).
> salida  = carpeta donde cada herramienta deja sus resultados: <PROY>/_salidas/<area>/ (se crea sola).
> Regla: las herramientas nunca escriben dentro de herramientas/; leen y escriben en el proyecto desde el que se lanzan.

Paquetes de terceros: ninguno · Variables de entorno: COMFY_API, PBB_PROYECTO · 31 líneas

### `salida_segura.py`

> Ruta de salida que nunca sobrescribe (regla de Anton, V729: un clip que ya esta en la secuencia de Premiere se corrompe si se reescribe).
> Uso:  from salida_segura import libre ; out = libre("V729_ES_subs_cajas.mov")  # -> V729_ES_subs_cajas.mov, o _v2, _v3... si ya existe
> Importable desde cualquier script de herramientas/ (anade _comun al path).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 17 líneas


## herramientas/artefactos/mesa_de_prompts

### `aditivos_meta.py`

> Mesa de prompts - ADITIVOS («Extras» en la pantalla): frases que se anaden al final de un prompt.
> 
> Cada aditivo puede llevar, ademas de `id` y `texto`:
>   nombre  nombre corto para el boton (el texto completo sale al pasar el raton y va en el prompt)
>   fases   fases en las que se OFRECE en la lista de Extras (si no tiene, se ofrece en todas)
>   auto    fases en las que se AÑADE SOLO a todo prompt, sin que nadie lo marque (una tarjeta puede quitarlos con `sin_auto: true`)
> Esos datos viven en plantilla_proyecto/_mesa_local/config/aditivos.json; los proyectos antiguos (que tienen su propia copia sin esos campos) los reciben por id al cargar.
> Lo usan la web (via /api/state), generar_tomas.py, construir_jobs.py y preparar_manuales.py: asi el prompt que ves es el que se envia.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 52 líneas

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

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 167 líneas

### `aprobados.py`

> Mesa de prompts - carpeta de tomas APROBADAS en 1080 con el nombre de la secuencia.
> 
> Cuando un clip queda APROBADO en la mesa (o Anton sube uno hecho en Flow, que entra ya aprobado), se copia solo a
> <proyecto>/APROBADOS_1080/<Vxx>_T##.mov  (p. ej. V565_T01.mov; la union T44+T45 queda como V565_T44.mov), para seguir la secuencia del montaje.
>   - clip de API a 360p: se escala a 1080 y se copia el 1080;
>     se escala con el ESCALADOR PORTABLE (escalador_portable/escalar.py: receta de upscale basic 65 % Nomos + 35 % lanczos + grano, ONNX, vale en AMD/NVIDIA/CPU, sin ComfyUI).
>   - clip de Flow a 720p (o de cualquier resolucion < 1080 de ancho): se escala a 1080 igual que los de API (comprobado de punta a punta el 1 dic 2026);
>   - clip que ya es >= 1080 (Flow 1080p, paquetes): no se reescala.
>   - FORMATO DE ENTREGA (decidido por Anton el 30 nov 2026, automatico): ProRes .mov, todo fotograma clave (decodifica rapido en Premiere), audio PCM 48 kHz, 10 bits 4:2:2,
>     con el perfil elegido por la duracion para que el peso no se dispare (~22 MB/s HQ, ~15 MB/s 422, ~10 MB/s LT a 1080x1920 y 24 fps; un clip pesa como maximo ~180 MB):
>       hasta 8 s -> ProRes 422 HQ · hasta 12 s -> ProRes 422 · mas de 12 s -> ProRes 422 LT.
>     TAKES_1080/ conserva el escalado en mp4 (intermedio); lo que se monta es APROBADOS_1080/*.mov. Los .mp4 antiguos ya recodificados se respetan mientras esten al dia.
>   - si Anton cambia la version aprobada, la carpeta se actualiza; si deja de haber clip aprobado, el archivo viejo pasa a APROBADOS_1080/_retirados/ (no se borra nada).
> Lo llama el servidor de la mesa tras guardar una tarjeta V_T## (SOLO si el interruptor «Escalado auto» de la barra esta encendido;
> ver `escalado_automatico` en servidor_local.py) y se puede lanzar a mano (desde trabajo/videos/<Vxx>/):
>   python <repo>\herramientas\artefactos\mesa_de_prompts\aprobados.py --todo        (todas las tarjetas, UNA DETRAS DE OTRA)
> …

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 294 líneas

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

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 115 líneas

### `arco_gemini.py`

> Mesa de prompts - ANALISIS UNICO DEL VIDEO COMPLETO por ESCENAS (se hace UNA vez, al inicio del proyecto, y acompana todo el proyecto).
> 
> Por que existe: la API de Gemini no recuerda entre llamadas, y mandarle el video entero en cada toma cuesta ~263 tokens por segundo. Se le manda UNA vez y su lectura se guarda como TEXTO
> (barato de reenviar: 2-4k tokens) y como datos: _mesa_local/escenas.json. No se vuelve a generar mientras los cortes no cambien (se guarda su huella).
> Parte de los cortes precisos de Anton hechos en Premiere (mapa_guion_cortes.json, que da las tomas y su tiempo): sin ellos no se lanza.
> 
> ESCENA = mismo espacio en el mismo lapso de tiempo (un video puede tener 1 o 100). Dentro de una escena el escenario es el mismo, pero el encuadre cambia por toma (plano mas cerrado,
> otra profundidad de campo, un contraplano que ensena OTRO LADO del espacio): eso lo manda el original. Como copiamos 1:1, los errores de continuidad del original se heredan:
> Gemini los marca (errores_original) con una decision recomendada (corregir si rompe lo que ve el espectador, ignorar si es sutil, preguntar si dudoso) y el director decide en la tarjeta.
> 
> Uso (desde trabajo/videos/<Vxx>/, con mapa_guion_cortes.json y el video completo del original):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\arco_gemini.py --dry          # NO llama: video elegido, peso, duracion, tomas y tokens aproximados
>     python ...\arco_gemini.py [--video ruta.mp4] [--modelo gemini-3.5-flash]           # llama una vez; guarda CLIPS/mapa/ESCENAS.gemini.json + _mesa_local/escenas.json + arco en criterio_proyecto.md
>     python ...\arco_gemini.py --forzar                                                  # repite (si cambiaron los cortes); conserva anclas y decisiones de las escenas y errores que no cambiaron
>   Sin --forzar no repite mientras la huella de los cortes sea la misma. Si cambiaron, avisa y para.
> Siembra en las tarjetas de cada toma: escena_id, escena_nombre y, si hay error del original, error_original {descripcion, gravedad, recomendada, decision:'' (la pone el director)}.
> …

Paquetes de terceros: escenas, uso_log · Variables de entorno: GEMINI_API_KEY, MESA_VISOR_MODELO · 171 líneas

### `armar_prompt.py`

> Mesa de prompts - ARMAR EL PROMPT de una toma de video a partir de un spec minimo y la biblioteca (personajes, lugares, bloques). Claude no lee el prompt expandido.
> 
> Que hace: lee _mesa_local/specs/T##.json (solo lo propio de la toma: resumen, objetos, eventos, miradas, camara, emocion, voces, sonido, consistencia, que personajes con que ropa,
> que lugar) y lo expande con _mesa_local/biblioteca/personajes.json, lugares.json y herramientas/.../formulas/bloques.json al prompt completo de Omni.
> Entrada:  _mesa_local/specs/T##.json  (campos al final)  +  biblioteca del proyecto  +  formulas/bloques.json (global, viaja con la mesa).
> Salida:   por defecto IMPRIME solo un resumen (tokens aprox., refs, avisos). --ver imprime el prompt; --escribir lo guarda en la tarjeta V_T##.json (prompt_final).
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\armar_prompt.py T01 [T02 ...|--todo] [--comparar] [--ver] [--escribir] [--forzar]
>   --comparar  compara con el prompt_final/prompt_es que ya tiene la tarjeta (palabras en comun, sin tocar nada).
>   --escribir  guarda en la tarjeta prompt_final y prompt_armado_sha; si el director edito el prompt a mano desde el ultimo armado, NO lo pisa (usa --forzar).
> Cuando NO usarlo: el acting, el dialogo y las miradas de cada toma se escriben a mano en el spec; esto solo expande lo estable. No genera nada de pago.
> Formulas de acciones: en el spec, "formulas": [{"id", "params"}]; `--formulas` lista las que hay (formulas/acciones.json).
> Campos del spec: duracion, resumen (o intro_texto verbatim), personajes [{id, ropa}], lugar {id, anclajes} o lugar_texto, objetos, eventos, miradas, camara, emocion,
>   voces {nadie:"..."} o {dialogo:[{quien, tono, frase, matiz}]} o voces_texto (verbatim), sonido, consistencia, imagen_limpia (true/false).

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 181 líneas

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

Paquetes de terceros: lecciones, preparacion, uso_log · Variables de entorno: ninguna · 151 líneas

### `catalogo_scripts.py`

> Mesa de prompts - CATALOGO CORTO DE SCRIPTS: una linea por script de la mesa (que hace + como se lanza), sacada de su docstring, para que Claude lo lea UNA vez
> en vez de abrir cada .py o la referencia larga (docs/referencia_herramientas.md, ~110 KB).
> 
> Entrada:  los .py de esta carpeta (solo lee sus docstrings; no ejecuta nada).
> Salida:   CATALOGO_SCRIPTS.md junto a este script (~3k tokens). Imprime solo cuantos scripts catalogo.
> Uso (desde cualquier carpeta):  python <repo>\herramientas\artefactos\mesa_de_prompts\catalogo_scripts.py
> Cuando NO usarlo: no sustituye al docstring completo; ante una duda, `python <script> --ayuda` o leer solo su docstring. Se regenera al anadir o cambiar un script.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 44 líneas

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

Paquetes de terceros: PIL, cv2, numpy, uso_log · Variables de entorno: ninguna · 461 líneas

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

Paquetes de terceros: aditivos_meta, uso_log · Variables de entorno: ninguna · 83 líneas

### `contexto_toma.py`

> Mesa de prompts - CONTEXTO PARA ESCRIBIR EL PROMPT DE UNA TOMA (~400-700 tokens), todo en un bloque, sin abrir la tarjeta entera.
> 
> Junta lo que Claude necesita ademas de entender el clip: (1) la intencion de la escena y de cada actor ya aprobada, (2) donde encaja la toma en el arco de la historia,
> (3) como entra y como sale la toma por sus vecinas (emocion, ultima/primera frase, para frases compartidas y emocion constante; NO ropa ni raccord de imagen: eso lo deciden las imagenes),
> (4) las lecciones de prompt que tocan a esta toma (formulas/lecciones.json), (5) lo que ya fallo en esta toma (notas del director de intentos anteriores).
> El arco se lee de _mesa_local/criterio_proyecto.md, seccion «Arco», con lineas tipo `T05-T08: aqui el marido se rompe por primera vez`.
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\contexto_toma.py T05 [T06 ...]
> No genera nada ni gasta. No sustituye a mapa_acciones.py ni al visor de Gemini: es lo que rodea a la toma.

Paquetes de terceros: escenas, lecciones, uso_log · Variables de entorno: ninguna · 143 líneas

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

Paquetes de terceros: PIL, cv2, numpy, uso_log, whisper · Variables de entorno: LLAMACPP_DIR, QWENVL_GGUF, QWENVL_MMPROJ, WHISPER_PT · 674 líneas

### `detectar_cortes.py`

> Mesa de prompts - detecta los cortes de plano de un video y escribe cortes_premiere.json
> ({"inicios": [0.0, t2, ...], "fin": duracion}) + el primer fotograma de cada plano en STILLS/inicios/T<nn>.png (y .jpg).
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\detectar_cortes.py --video REF\V623_Reference.mp4 [--umbral 0.25] [--offset 0.08]
> Sin dependencias (solo ffmpeg/ffprobe en el PATH). Revisa el resultado con una hoja de contactos: los cortes falsos (zoom,
> movimiento fuerte) se descartan editando cortes_premiere.json.

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 62 líneas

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

### `escenas.py`

> Mesa de prompts - ESCENAS del proyecto (datos de _mesa_local/escenas.json) y errores heredados del original.
> 
> ESCENA = mismo espacio en el mismo lapso de tiempo. Dentro de una escena el escenario es el mismo y el encuadre cambia por toma (lo manda el original); un contraplano que ensena otro lado
> del espacio es un LADO de la escena: se aprueba una vez y las demas tomas de ese lado lo reutilizan. El ANCLA de una escena es la imagen aprobada de su escenario.
> Los errores de continuidad del original se heredan (copiamos 1:1): cada uno tiene una decision del director (corregir | ignorar | preguntar) en la tarjeta de su toma.
> Lo crea arco_gemini.py (una vez por proyecto); esto lo lee y lo mantiene.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\escenas.py --listar                 # una linea por escena (tomas, lugar, ancla, errores pendientes)
>     python ...\escenas.py --errores                                                           # errores del original por decidir y los ya decididos
>     python ...\escenas.py --ancla E02 ruta/imagen.png [--lado principal]                      # fija la imagen aprobada del escenario (o de un lado) de esa escena
>     python ...\escenas.py --decidir T29 corregir|ignorar|preguntar [--nota "..."]              # registra la decision sobre el error del original de esa toma
> No genera nada ni gasta.

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 245 líneas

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

Paquetes de terceros: uso_log · Variables de entorno: MAGNIFIC_API_KEY · 145 líneas

### `generar_tomas.py`

> Mesa de prompts - GENERADOR MANUAL de tomas de video (fase 8).
> 
> Lo lanza Claude a mano, una tanda cada vez; no hay proceso vigilando ni boton en la mesa (Anton quito el lanzador automatico el 24 nov 2026).
> Genera con Omni (API; 360p, o 720p si la ruta de la tarjeta es api720: paquete de Selvia o caras chicas) las tarjetas V_T## indicadas EN ESE ORDEN, de 2 en 2, pasa el QC (qc.py) y registra cada clip como resultado nuevo
> (pendiente de la aprobacion de Anton). Se detiene al llegar al tope diario de peticiones (cuota de Omni 1.2 Tier 1 = 40) o de gasto. Sin reintentos.
> Solo genera tarjetas con estado «aprobado» y ruta api360. Una tarjeta ya generada con el mismo prompt (huella) se salta, salvo --rehacer.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>   python <repo>\herramientas\artefactos\mesa_de_prompts\generar_tomas.py --ids V_T05,V_T06 [--rehacer] [--tope 40] [--tope-usd 15] [--concurrencia 2]
> Las claves se leen de .env (Gemini) y de la variable de usuario ELEVENLABS_API_KEY al usarlas; nunca se imprimen.

Paquetes de terceros: aditivos_meta, uso_log · Variables de entorno: ELEVENLABS_API_KEY · 254 líneas

### `hoja_resultados.py`

> Mesa de prompts - hojas de contacto original | resultado para revisar un lote de imagenes de golpe.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\hoja_resultados.py --spec spec_lote1.json --out TOMAS/hojas_lote1 [--por-hoja 6]
> Para cada entrada del spec cuyo fichero de salida existe, pega el primer ref (el original, volteado si procede) a la izquierda
> y el resultado a la derecha, con el nombre de la toma. Escribe <out>_<k>.jpg.

Paquetes de terceros: PIL, uso_log · Variables de entorno: ninguna · 48 líneas

### `hojas_tiras.py`

> Mesa de prompts - HOJAS DE TIRAS: agrupa las tiras ya hechas (CLIPS/tira/T<nn>.jpg) en hojas de
> contacto para leer varios planos de un vistazo, SIN Pillow (solo ffmpeg). Sale una hoja por tanda de
> planos, con los planos en el orden de los cortes.
> 
> Uso (desde trabajo/videos/<Vxx>/, con CLIPS/tira/ de preparar_clips.py):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\hojas_cortes.py                # todas las tiras, 5 por hoja
>     python ...\hojas_cortes.py [--de 1 --hasta 17] [--por-hoja 4] [--ancho 360] [--out CLIPS/mapa/hojas]
> Para leerlas: abrir los jpg (o mostrarlos al director). No re-mide los cortes: usa lo que hay en disco.

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 64 líneas

### `intentos.py`

> Mesa de prompts - REGISTRO DE INTENTOS de una toma: que se probo, que cambio de un intento a otro, que dijo el director y que fallo. Para reintentar sin releer los resultados.
> 
> Que hace: lee los resultados de la tarjeta V_T##.json (cada intento guarda su prompt, nota del director, via, coste) y muestra UNA linea o dos por intento, con lo que cambio el
> prompt respecto al intento anterior (frases anadidas y quitadas, calculadas solo). Tu diagnostico (categoria del fallo, el cambio que hiciste, la leccion) se anota aparte con --anotar
> y queda en la tarjeta (campo intentos_notas); la mesa lo pinta en el bloque "Intentos" de la tarjeta.
> Antes de reintentar una toma: ejecuta esto, NO abras los resultados completos. No repitas un cambio que ya fallo; cambia UNA sola cosa por intento.
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\intentos.py T04              # registro de la toma
>     python <repo>\herramientas\artefactos\mesa_de_prompts\intentos.py T04 --anotar 3 --fallo continuidad --cambio "..." --leccion "..."
>     python <repo>\herramientas\artefactos\mesa_de_prompts\intentos.py --todo           # resumen del proyecto: tomas con 2+ intentos
> Categorias de fallo (lista cerrada): objeto, mirada, voz, camara, corte, continuidad, moderacion, texto, acting, producto, otro.
> Cuando NO usarlo: para ver el clip o el prompt completo (abre la tarjeta o el resultado). No genera nada ni gasta.

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 124 líneas

### `jobs_desde_mesa.py`

> Mesa de prompts - construye un jobs.json de gemini_run.py desde las tarjetas de UNA FASE de la mesa local, con el prompt tal cual
> esta ahora en la tarjeta (prompt_es + "Consideraciones: ..." si hay) y sus refs en orden.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\jobs_desde_mesa.py --fase swapA --destino "TOMAS/SWAP/{t}_swap_v{v}.png" --v 1 \
>            [--solo T01 T05] [--salida jobs_swap.json] [--aspect 9:16] [--size 2K]
> `{t}` = titulo corto de la tarjeta (T01...) sacado del id (S_T01 -> T01). Las rutas de las refs son relativas al proyecto o a
> _mesa_local/media. Las salidas van relativas a la raiz del repo (donde esta .env), como pide gemini_run.py.

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 57 líneas

### `jobs_limpiar_planos.py`

> Mesa de prompts - arma un jobs.json de gemini_run.py para LIMPIAR el primer fotograma de cada plano
> (quitar subtitulos, rotulos y etiquetas quemadas) con Nano Banana 2.1.
> 
> Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json y STILLS/inicios/T<nn>.png):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\jobs_limpiar_planos.py [--solo 1 2 5] [--v 1] [--prompt "..."]
>     cd <repo> ; python .claude\skills\drama-ad-machine\scripts\gemini_run.py --jobs trabajo\videos\<Vxx>\jobs_limpios.json
> Salida: TOMAS/LIMPIOS/T<nn>_limpio_v<v>.png. Las rutas del jobs son relativas a la raiz del repo (donde esta .env).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 44 líneas

### `lecciones.py`

> Mesa de prompts - LECCIONES DE PROMPT: la memoria de los errores que el director ya corrigio, para no repetirlos.
> 
> Que hace:
>   1. BALANCE: lee las notas del director (pedidos de cambio, notas de resultados rechazados, correcciones) de TODOS los proyectos con mesa (trabajo/videos/*/_mesa_local, sin los _SIM*),
>      las clasifica en familias de error (lista cerrada, por palabras clave) y cuenta notas, tomas distintas y proyectos por familia, y cuantas siguen apareciendo DESPUES de que existiera su leccion.
>   2. LECCIONES: formulas/lecciones.json guarda una regla de prompt por familia (la que Claude debe aplicar al escribir). `--para T##` imprime solo las que tocan a esa toma (pocas lineas).
>   3. CIERRE DEL CIRCUITO: cambios_mesa.py etiqueta cada nota nueva del director con su familia y dice si ya habia leccion (entonces no se aplico: reescribirla mas fuerte) o no (proponer una).
> 
> Uso (desde trabajo/videos/<Vxx>/ salvo --balance, que mira todos los proyectos):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\lecciones.py --balance [--proyectos V565,V569] [--guardar]   # tabla de familias (--guardar escribe veces/ultima_vez en lecciones.json)
>     python ...\lecciones.py --para T05                         # lecciones que tocan a esa toma (segun su tarjeta)
>     python ...\lecciones.py --listar                           # todas las lecciones, una linea cada una
>     python ...\lecciones.py --anadir FAMILIA --regla "..." [--aplica dialogo,paquete] [--titulo "..."]   # crea o reemplaza la leccion de esa familia (queda 'por_validar' hasta que Anton la confirme)
>     python ...\lecciones.py --validar FAMILIA                  # pasa la leccion a 'activa' (Anton la confirmo con un clip aprobado)
>     python ...\lecciones.py --clasificar "texto de una nota"   # dice a que familias pertenece
> No genera nada ni gasta. Es una ayuda para escribir mejores prompts; la decision visual sigue siendo del director.

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 283 líneas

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

Paquetes de terceros: PIL, uso_log · Variables de entorno: ELEVENLABS_API_KEY · 146 líneas

### `mapa_guion.py`

> Mesa de prompts - MAPA GUION -> CORTES: escribe mapa_guion_cortes.json (lo que espera
> arco_gemini.py, preparar_clips.py y sembrar_*) a partir del .srt del original y de cortes_premiere.json.
> 
> Por que existe: los cortes ya estan (cortes_premiere.json) y la transcripcion con tiempos tambien
> (.srt del ASR). Lo que falta es unirlos: que frase cae en cada toma, con el texto original y el
> nuestro. Se hace por palabra proporcional al tiempo del ASR, asi un corte que parte una frase queda
> reflectado en las dos tomas (con solape).
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_guion.py --srt REF\V28_transcripcion_original.srt
>     ... [--cortes cortes_premiere.json] [--csv REF\V28_mapa_frases.csv] [--tipo "con personajes"]
>     ... --csv con columnas n,original,nuestro (la columna nuestra es OPCIONAL: sin csv se numeran
>         solo las frases del srt y se deja 'nuestro' vacio para rellenarlo a mano).
>     ... --tipo: valor fijo para TODAS las tomas (se corrige a mano tras ver la hoja de contactos).
> Sin dependencias (stdlib). No llama a la nube ni usa GPU.

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 150 líneas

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

Paquetes de terceros: PIL, uso_log · Variables de entorno: ninguna · 289 líneas

### `mapa_simple.py`

> Mesa de prompts - MAPA DE PLANOS en UNA imagen: un fotograma por plano (el de una carpeta), con su numero, sus tiempos y la frase
> en español de ese plano. Sirve para el "mapa limpio" (fotogramas sin rotulos ni subtitulos) y para el "mapa final" (cada personaje en su sitio).
> 
> Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json y mapa_guion_cortes.json):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_simple.py --carpeta TOMAS\LIMPIOS --patron "T{n:02d}_limpio_v1.png" \
>            --titulo "V623 - mapa limpio" --salida MAPA_LIMPIO.jpg [--cols 5] [--ancho 300] [--ingles]
> `--patron` admite {n} (numero de plano). Si un fotograma falta, se marca "sin frame".

Paquetes de terceros: PIL · Variables de entorno: ninguna · 75 líneas

### `medir_datos.py`

> Mesa de prompts - MEDIR EL PESO DE DATOS de un proyecto de mesa (cuanta red gasta un video):
> suma, por carpetas y tipos, lo que se DESCARGA de la API (clips de Omni en TAKES, imagenes), lo que se
> SUBE (frames, hojas de personajes, swaps), el video de referencia y las llamadas de generacion registradas
> en TAKES/_jobs. Sirve para saber cuanto consumo de internet tiene un video antes de lanzarlo (moviles, 4G).
> 
> Entrada:  la carpeta del proyecto de mesa (trabajo/videos/.../V<n>).
> Salida:   informe por consola (MB por carpeta y tipo, por clip, nº de llamadas, subida estimada x1,33 por base64).
> Uso (desde cualquier carpeta):  python <repo>\herramientas\artefactos\mesa_de_prompts\medir_datos.py "trabajo\videos\cayenne\V2"
> Cuando NO usarlo: no mide el trafico real de red (no ve reintentos, ni lo que gasta el navegador, ni el subo de Drive);
> es un cálculo sobre lo que hay en disco. Para el consumo real, mirar el contador del operador.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 95 líneas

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

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 18 líneas

### `preparacion.py`

> Mesa de prompts - COMPUERTA «lista para prompt» y toma PILOTO por escena (la misma regla que aplica la web, para que Claude la vea por terminal).
> 
> Una toma de video no pide su prompt hasta tener: frame inicial aprobado (y su swap/limpio/paquete aprobados), escenario de su escena aprobado, intencion aprobada,
> destino elegido por el director y el error del original decidido. Cada escena se genera empezando por su toma PILOTO (la primera): hasta que su clip no esta aprobado,
> las demas de la escena no piden generacion. «Saltar la compuerta» (campo compuerta_saltada) es una excepcion visible, toma a toma.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\preparacion.py            # resumen: cuantas tomas listas, cuales y que les falta (una linea por escena)
>     python ...\preparacion.py T21                                                    # que le falta a esa toma, y quien es el piloto de su escena
> No genera nada ni gasta. Lo importa cambios_mesa.py (avisa si piden prompt de una toma sin preparar).

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 123 líneas

### `preparar_clips.py`

> Mesa de prompts - prepara, por cada corte del original, lo que necesita la fase de tomas de video:
>   CLIPS/orig/T<nn>.mp4      el corte exacto del original (con su audio; H.264 casi sin perdida)
>   CLIPS/tira/T<nn>.jpg      tira de 6 fotogramas del corte (para que Claude y Anton lo lean de un vistazo)
>   STILLS/finales/T<nn>.png  ultimo fotograma del corte (punto de partida si hace falta un frame final)
> 
> Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json y REF/<video>.mp4):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\preparar_clips.py --video REF\V565_Reference.mp4 [--solo 67 68]

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 59 líneas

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

Paquetes de terceros: aditivos_meta · Variables de entorno: ninguna · 52 líneas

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

### `resumen_planos.py`

> Mesa de prompts - RESUMEN DE PLANOS del proyecto: una linea por toma (~50 tokens x 100 tomas = ~5k) para leer UNA vez el plano completo, sin imagenes ni tarjetas.
> 
> Que hace: recorre las tarjetas de video (_mesa_local/items/V_T*.json) y escribe una linea por toma: numero, tiempo, escena, quien y que pasa, dialogo y en que etapa va
> (prompt pendiente / aprobado, clip por revisar / corregir / aprobado, numero de intentos). Lo guarda en _mesa_local/RESUMEN_PLANOS.md (para releer tras una compactacion del chat) y
> lo imprime. Lee una vez al empezar el chat y de nuevo tras compactar; para el detalle de una toma usa ver_toma.py.
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\resumen_planos.py [--solo-escritura] [--desde T10 --hasta T20]
>   --solo-escritura  guarda el fichero sin imprimir. --desde/--hasta  recorta el rango impreso (el fichero siempre lleva todas).
> Cuando NO usarlo: para ver una toma concreta (ver_toma.py) ni para el historial de reintentos (intentos.py). No modifica las tarjetas ni genera nada.

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 84 líneas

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

Paquetes de terceros: PIL, uso_log · Variables de entorno: ninguna · 77 líneas

### `sembrar_planos.py`

> Mesa de prompts - siembra (o actualiza) las tarjetas de PLANOS LIMPIOS (fase `limpios`) y de PAQUETE EN LOS PLANOS (fase `paqplanos`)
> a partir de lo que hay en disco. Idempotente: puede repetirse; conserva el estado y la nota de cada resultado ya registrado.
> 
> Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json y mapa_guion_cortes.json):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\sembrar_planos.py --paquete 1 5 6 7 8 11 12 13 \
>         --aprobados T08:4 --descartar-v 1 --prompts 1=prompt_paquete.txt 2=prompt_paquete_t08.txt 4=prompt_paquete_t08_v4.txt
> Lee TOMAS/LIMPIOS/T<nn>_limpio_v<v>.png y TOMAS/PAQUETE/T<nn>_paq_v<v>.png. Fotograma original: STILLS/inicios/T<nn>.jpg.

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 98 líneas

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

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 94 líneas

### `sembrar_vo.py`

> Mesa de prompts - siembra la fase «9 · VO»: una tarjeta por cada frase de voz en off, generada con el PERSONAJE HABLANDO A CAMARA.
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

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 192 líneas

### `servidor_local.py`

> Mesa de prompts LOCAL (sin la nube de claude.ai: sin limite de tamano, sirve imagenes y VIDEOS en HD).
> 
> Uso (desde trabajo/videos/<Vxx>/, que es la carpeta del proyecto):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\servidor_local.py [--puerto 8765] [--no-abrir]
> Abre http://127.0.0.1:8765 en el navegador.
> 
> Datos:  <proyecto>/_mesa_local/items/<id>.json   (una pieza por fichero, los mismos campos que la mesa antigua)
>         <proyecto>/_mesa_local/config/{aditivos,fases,personajes}.json   ({"lista": [...]})
>         <proyecto>/_mesa_local/escalada_estado.json   (va contando el «Escalar todos» en curso)
>         ~/.mesa_prompts/escalado.json   ({"automatico": true|false}) interruptor DEL PC para el escalado a 1080:
>                 apagado = al aprobar no se escala nada; se lanza con el boton «Escalar todos» de la barra, en secuencia.
> Medios: cualquier ruta relativa de una pieza (ref/..., res/..., TOMAS/B/T48_B_v1.png, VIDEOS/x.mp4) se sirve de
>         <proyecto>/_mesa_local/media/<ruta> y, si no esta, de <proyecto>/<ruta>. Con soporte de Range (videos).
> Claude (u otro script) puede editar los .json directamente: la pagina se refresca sola en 2-3 s.
> Solo escucha en 127.0.0.1.

Paquetes de terceros: PIL, aditivos_meta, aprobados, aprobados_imagenes, transcribir_tomas, uso_log · Variables de entorno: ninguna · 808 líneas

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

Paquetes de terceros: aprobados, uso_log · Variables de entorno: ELEVENLABS_API_KEY, ELEVENLABS_STT_MODEL · 280 líneas

### `uso_informe.py`

> Mesa de prompts - INFORME DE USO: que sobra y que falta, a partir de _mesa_local/uso/uso.jsonl (+ tiempos.json y, si se pide, el chat de Claude).
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\uso_informe.py                 # escribe _mesa_local/uso/INFORME_USO.md y muestra el resumen
>     python ...\uso_informe.py --chat auto                                                 # suma tambien el chat de Claude (herramientas llamadas y tokens) del proyecto
>     python ...\uso_informe.py --chat C:\ruta\sesion.jsonl                                 # un chat concreto
> Secciones: resumen, tiempo por fase, orden real de las fases, acciones mas usadas, controles ofrecidos que NO se usaron (candidatos a sobrar), ciclos de correccion por toma,
> compuertas saltadas, errores, notas de uso (falta / sobra / bug / idea), scripts que ha usado Claude y (con --chat) coste del chat por herramienta.
> Solo lee; no genera nada ni gasta.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 192 líneas

### `uso_log.py`

> Mesa de prompts - REGISTRO DE USO (para ver que sobra y que falta de la mesa). Escribe una linea JSON por evento en <proyecto>/_mesa_local/uso/uso.jsonl.
> 
> Lo alimentan tres fuentes, sin que nadie tenga que hacer nada:
>   - la pagina (clics, cambios, cambios de fase, errores, controles que se ofrecen, notas de uso) via /api/uso;
>   - el servidor (cada guardado de tarjeta: que campos cambian y cuanto texto, nunca el texto; errores);
>   - los scripts de Claude (cada ejecucion: nombre y argumentos).
> No guarda prompts, notas ni contenido de tarjetas: solo nombres de campos, longitudes y etiquetas de botones. Nada sale del PC y nada se commitea (esta dentro de _mesa_local).
> 
> Uso desde un script (ya lo llevan los principales; busca el proyecto subiendo desde la carpeta actual):
>     import uso_log; uso_log.script(__file__)
> Uso por terminal (Claude o Anton, para dejar una nota de lo que sobra, falta o no funciona):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\uso_log.py nota "texto" --tipo falta|sobra|bug|idea|bien [--toma T21]
> El informe: uso_informe.py.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 67 líneas

### `validar_specs.py`

> Mesa de prompts - valida los specs de tomas de video (_mesa_local/seed_video/T*.json) ANTES de sembrarlos.
> Comprueba: JSON valido, campos obligatorios, duracion entera 3-15, ruta, <= 6 refs y que existan, frame inicial primero, claves de interpretacion,
> prompt sin etiquetas @ImageN / <FIRST_FRAME>, palabras que rebajan la emocion, y que cada frase de dialogo del corte aparezca en el prompt.
> Uso (desde trabajo/videos/<Vxx>/):  python <repo>\herramientas\artefactos\mesa_de_prompts\validar_specs.py

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 85 líneas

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

### `ver_toma.py`

> Mesa de prompts - VER UNA TOMA en ~400-600 tokens, sin abrir la tarjeta entera (una tarjeta de video pesa 6-11k tokens por sus resultados, transcripciones y prompts duplicados).
> 
> Que hace: lee _mesa_local/items/V_T##.json y muestra solo lo que hace falta para decidir: titulo, rango, ruta, estado del prompt y del clip, referencias (solo nombres),
> frase original y nuestro dialogo, ficha_ia, preguntas y respuestas, correcciones, consideraciones, riesgos, tamano del prompt_final y su inicio, y el ULTIMO resultado.
> No muestra los resultados completos, ni transcripciones, ni el prompt entero (para eso: --prompt, o intentos.py T## para el historial).
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\ver_toma.py T10 [T11 ...] [--prompt] [--interpretacion]
>   --prompt          imprime tambien el prompt_final (o prompt_es) entero.
>   --interpretacion  imprime la interpretacion antigua (quien/emocion/miradas/manos/camara/inicio/fin) aunque la tarjeta tenga preguntas.
> Cuando NO usarlo: para el historial de intentos usa intentos.py; para el plano completo del proyecto usa resumen_planos.py. No modifica nada.

Paquetes de terceros: uso_log · Variables de entorno: ninguna · 101 líneas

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

### `visor_gemini.py`

> Mesa de prompts - SEGUNDO VISOR IA de una toma: manda el corte original (con audio) a un modelo de Google (API de Google AI Studio) y guarda su ficha.
> 
> Por que existe: el mapa de acciones (un fotograma cada 0,5 s) no basta para entender tomas dificiles (que un beso es insistente y no tierno, que un "estoy cansada" es un
> rechazo). Un modelo que ve el VIDEO con su audio aporta una segunda lectura independiente, que se compara con la de Claude y con el ojo del director.
> 
> Cada toma se analiza en DOS pasadas, con el mismo esquema de ficha:
>   1) CIEGA: el clip solo (sin guion ni historia). Dice que ve y que oye.
>   2) CON CONTEXTO: el clip + la historia del proyecto (criterio_proyecto.md) + los dialogos del original y del guion nuestro + lo que pasa en la toma anterior y la siguiente.
>      Dice que significa: intencion, subtexto, y marca donde la lectura con contexto cambia lo que vio a ciegas.
> Si las dos difieren, el contexto esta sesgando o la toma es ambigua: eso se le pregunta al director.
> 
> Uso (desde trabajo/videos/<Vxx>/, con CLIPS/orig/T##.mp4, mapa_guion_cortes.json y, si existe, _mesa_local/criterio_proyecto.md):
>     python <repo>\herramientas\artefactos\mesa_de_prompts\visor_gemini.py T01 T02 T03 [--modelo gemini-3.5-flash] [--forzar] [--solo ciega|contexto]
> Salida: CLIPS/mapa/T##.visor_gemini.json  (ambas pasadas, modelo, tokens usados). No toca la mesa ni genera nada de pago de video.
> Modelo: --modelo o variable MESA_VISOR_MODELO (por defecto gemini-3.5-flash). La clave GEMINI_API_KEY se lee de .env del repo; nunca se imprime.
> Coste: se imprimen los tokens de cada llamada; el precio depende del modelo (ver la pagina de precios de AI Studio). Un clip de 6-15 s son unos miles de tokens.
> …

Paquetes de terceros: uso_log · Variables de entorno: GEMINI_API_KEY, MESA_VISOR_MODELO · 156 líneas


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

### `identificar_musica_shazam.py`

> Identifica con Shazam la cancion de un audio (normalmente musica.wav de separar_musica.py).
> uso: python herramientas/audio/identificar_musica_shazam.py <audio> [--paso=15] [--dur=12]
> Corta tramos de --dur s cada --paso s, sube cada uno a Shazam (sale audio a un servicio externo) y escribe
> "segundo | titulo - artista" por tramo. Si todos dan lo mismo, esa es la cancion de la referencia.
> Requisito: ffmpeg y shazamio (python -m pip install --user shazamio). Pasale la musica ya separada
> (herramientas/audio/separar_musica.py); con voces encima falla mas.

Paquetes de terceros: shazamio · Variables de entorno: ninguna · 37 líneas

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

### `separar_stems_demucs.py`

> Separa un audio en los 4 stems de demucs (vocals, drums, bass, other) y arma mezclas de «musica» para elegir de oido.
> uso (desde la raiz del repo, con el python del venv de demucs):
>   trabajo/_tools/venv_demucs/Scripts/python.exe herramientas/audio/separar_stems_demucs.py <audio_o_video> <carpeta_salida> [--modelo htdemucs_ft] [--prefijo V569]
> Deja en <carpeta_salida>: <prefijo>_stem_vocals/drums/bass/other.wav, y las mezclas
>   <prefijo>_musica_A_bass+other.wav            (sin bateria: quita golpes y efectos, pierde la percusion de la propia musica)
>   <prefijo>_musica_B_bass+other+drums.wav      (con bateria: conserva el ritmo, pero se cuelan efectos secos)
> La mezcla A suele ser la mas limpia. Sin GPU tambien funciona, mas lento. Pesos de demucs: se bajan solos la primera vez.

Paquetes de terceros: demucs, numpy, soundfile, torch · Variables de entorno: ninguna · 47 líneas

### `sfx_desde_lista.py`

> Genera una pista de SFX con ElevenLabs Sound Generation a partir de una lista (JSON de Gemini: [{t,dur,sfx,screen}] con t='mm:ss.s' del vídeo ORIGINAL)
> y la coloca en la linea de tiempo del vídeo nuevo: tiempo escalado por duracion_nueva/duracion_original y encajado al corte mas cercano (si esta a <=0,6 s).
> Uso (desde la raiz del repo): python herramientas/audio/sfx_desde_lista.py lista.json --salida carpeta --orig 93.5 --nuevo 86.52 --cortes cortes.json [--saltar 3,7] [--solo-lista]
> Salida: carpeta/sfx_##_<t>.mp3 por efecto, carpeta/sfx_mezcla.wav (todo colocado) y carpeta/sfx_tiempos.txt. La clave ELEVENLABS_API_KEY se lee del entorno o de .env.

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 41 líneas

### `unir_trozos.py`

> Une trozos de audio de varios clips en un solo fichero (p. ej. una referencia de voz para ElevenLabs).
> Uso (desde trabajo/videos/<Vxx>/):
>   python <repo>\herramientas\audio\unir_trozos.py SALIDA_SIN_EXTENSION "TAKES/T08_v2.mp4:0.70-1.90" "TAKES/T09_v2.mp4:0.48-2.10" ... [--pausa 0.2]
> Cada trozo es  ruta:inicio-fin  (segundos). Salida: <SALIDA>.wav (44,1 kHz mono, sin comprimir) y <SALIDA>.mp3 (192 kb/s); entre trozos se mete una pausa corta
> (--pausa, 0,2 s por defecto) con fundido de 15 ms en cada corte para que no suene a clic. Imprime la duracion total. Los tiempos de palabra salen de palabras_toma.py.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 33 líneas


## herramientas/cayenne

### `refs_producto.py`

> Prepara las referencias de producto de Cayenne para la mesa de un proyecto.
> 
> Copia las referencias del paquete (trabajo/EMPAQUE_NUEVO/Cayena Pepper) y la capsula de la guia visual
> a _mesa_local/media/ref/ del proyecto, rebajadas a un maximo de 2048 px de lado largo (pesan menos y
> Nano Banana las lee igual). Deja ademas una tira de comprobacion en D:\TEMP\opencode.
> 
> Uso: python herramientas/cayenne/refs_producto.py <carpeta_del_proyecto> [--solo frente mano capsula]
> Ej: python ../../../../herramientas/cayenne/refs_producto.py . desde trabajo/videos/cayenne/V28/

Paquetes de terceros: PIL, cv2 · Variables de entorno: ninguna · 76 líneas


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


## herramientas/exr/_libs/numpy

### `__config__.py`

> (sin docstring)

Paquetes de terceros: numpy, yaml · Variables de entorno: ninguna · 170 líneas

### `__init__.py`

> NumPy
> =====
> 
> Provides
>   1. An array object of arbitrary homogeneous items
>   2. Fast mathematical operations over arrays
>   3. Linear Algebra, Fourier Transforms, Random Number Generation
> 
> How to use the documentation
> ----------------------------
> Documentation is available in two forms: docstrings provided
> with the code, and a loose standing reference guide, available from
> `the NumPy homepage <https://numpy.org>`_.
> 
> We recommend exploring the docstrings using
> `IPython <https://ipython.org>`_, an advanced Python shell with
> …

Paquetes de terceros: numpy · Variables de entorno: NPY_PROMOTION_STATE, NUMPY_MADVISE_HUGEPAGE · 939 líneas

### `_array_api_info.py`

> Array API Inspection namespace
> 
> This is the namespace for inspection functions as defined by the array API
> standard. See
> https://data-apis.org/array-api/latest/API_specification/inspection.html for
> more details.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 349 líneas

### `_configtool.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 39 líneas


## herramientas/exr/_libs/numpy/_core

### `__init__.py`

> Contains the core of NumPy: ndarray, ufuncs, dtypes, etc.
> 
> Please note that this module is private.  All functions and objects
> are available in the main ``numpy`` namespace - use that instead.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 203 líneas

### `_add_newdocs.py`

> This is only meant to add docs to objects defined in C-extension modules.
> The purpose is to allow easier editing of the docstrings without
> requiring a re-compile.
> 
> NOTE: Many of the methods of ndarray have corresponding functions.
>       If you update these docstrings, please keep also the ones in
>       _core/fromnumeric.py, matrixlib/defmatrix.py up-to-date.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 7131 líneas

### `_add_newdocs_scalars.py`

> This file is separate from ``_add_newdocs.py`` so that it can be mocked out by
> our sphinx ``conf.py`` during doc builds, where we want to avoid showing
> platform-dependent information.

Paquetes de terceros: numpy · Variables de entorno: PROCESSOR_ARCHITECTURE, PROCESSOR_ARCHITEW6432 · 381 líneas

### `_asarray.py`

> Functions in the ``as*array`` family that promote array-likes into arrays.
> 
> `require` fits this category despite its name not matching this pattern.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 130 líneas

### `_dtype.py`

> A place for code to be called from the implementation of np.dtype
> 
> String handling is much easier to do correctly in python.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 366 líneas

### `_dtype_ctypes.py`

> Conversion from ctypes to dtype.
> 
> In an ideal world, we could achieve this through the PEP3118 buffer protocol,
> something like::
> 
>     def dtype_from_ctypes_type(t):
>         # needed to ensure that the shape of `t` is within memoryview.format
>         class DummyStruct(ctypes.Structure):
>             _fields_ = [('a', t)]
> 
>         # empty to avoid memory allocation
>         ctype_0 = (DummyStruct * 0)()
>         mv = memoryview(ctype_0)
> 
>         # convert the struct, and slice back out the field
>         return _dtype_from_pep3118(mv.format)['a']
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 120 líneas

### `_exceptions.py`

> Various richly-typed exceptions, that also help us deal with string formatting
> in python where it's easier.
> 
> By putting the formatting in `__str__`, we also avoid paying the cost for
> users who silence the exceptions.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 162 líneas

### `_internal.py`

> A place for internal code
> 
> Some things are more easily handled Python.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 964 líneas

### `_methods.py`

> Array methods which are called by both the C-code for the method
> and the Python code for the NumPy-namespace function

Paquetes de terceros: numpy · Variables de entorno: ninguna · 252 líneas

### `_string_helpers.py`

> String-handling utilities to avoid locale-dependence.
> 
> Used primarily to generate type name aliases.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 100 líneas

### `_type_aliases.py`

> Due to compatibility, numpy has a very large number of different naming
> conventions for the scalar types (those subclassing from `numpy.generic`).
> This file produces a convoluted set of dictionaries mapping names to types,
> and sometimes other mappings too.
> 
> .. data:: allTypes
>     A dictionary of names to types that will be exposed as attributes through
>     ``np._core.numerictypes.*``
> 
> .. data:: sctypeDict
>     Similar to `allTypes`, but maps a broader set of aliases to their types.
> 
> .. data:: sctypes
>     A dictionary keyed by a "type group" string, providing a list of types
>     under that group.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 130 líneas

### `_ufunc_config.py`

> Functions for changing global ufunc configuration
> 
> This provides helpers which wrap `_get_extobj_dict` and `_make_extobj`, and
> `_extobj_contextvar` from umath.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 515 líneas

### `arrayprint.py`

> Array printing function
> 
> $Id: arrayprint.py,v 1.9 2005/09/13 13:58:44 teoliphant Exp $

Paquetes de terceros: _dummy_thread, numpy · Variables de entorno: ninguna · 1788 líneas

### `cversions.py`

> Simple script to compute the api hash of the current API.
> 
> The API has is defined by numpy_api_order and ufunc_api_order.

Paquetes de terceros: code_generators · Variables de entorno: ninguna · 13 líneas

### `defchararray.py`

> This module contains a set of functions for vectorized string
> operations and methods.
> 
> .. note::
>    The `chararray` class exists for backwards compatibility with
>    Numarray, it is not recommended for new development. Starting from numpy
>    1.4, if one needs arrays of strings, it is recommended to use arrays of
>    `dtype` `object_`, `bytes_` or `str_`, and use the free functions
>    in the `numpy.char` module for fast vectorized string operations.
> 
> Some methods will only be available if the corresponding string method is
> available in your version of Python.
> 
> The preferred alias for `defchararray` is `numpy.char`.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1429 líneas

### `einsumfunc.py`

> Implementation of optimized einsum.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1647 líneas

### `fromnumeric.py`

> Module containing non-deprecated functions borrowed from Numeric.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 4271 líneas

### `function_base.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 547 líneas

### `getlimits.py`

> Machine limits for Float32 and Float64 and (long double) if available...

Paquetes de terceros: numpy · Variables de entorno: ninguna · 455 líneas

### `memmap.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 362 líneas

### `multiarray.py`

> Create the numpy._core.multiarray namespace for backward compatibility.
> In v1.16 the multiarray and umath c-extension modules were merged into
> a single _multiarray_umath extension module. So we replicate the old
> namespace by importing from the extension module.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 1743 líneas

### `numeric.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 2707 líneas

### `numerictypes.py`

> numerictypes: Define the numeric type objects
> 
> This module is designed so "from numerictypes import \*" is safe.
> Exported symbols include:
> 
>   Dictionary with all registered number types (including aliases):
>     sctypeDict
> 
>   Type objects (not all will be available, depends on platform):
>       see variable sctypes for which ones you have
> 
>     Bit-width names
> 
>     int8 int16 int32 int64
>     uint8 uint16 uint32 uint64
>     float16 float32 float64 float96 float128
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 576 líneas

### `overrides.py`

> Implementation of __array_function__ overrides from NEP-18.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 188 líneas

### `printoptions.py`

> Stores and defines the low-level format_options context variable.
> 
> This is defined in its own file outside of the arrayprint module
> so we can import it from C while initializing the multiarray
> C module during import without introducing circular dependencies.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 32 líneas

### `records.py`

> This module contains a set of functions for record arrays.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1101 líneas

### `shape_base.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 996 líneas

### `strings.py`

> This module contains a set of functions for vectorized string
> operations.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1813 líneas


## herramientas/exr/_libs/numpy/_core/tests

### `_locales.py`

> Provide class for testing in French locale

Paquetes de terceros: pytest · Variables de entorno: ninguna · 72 líneas

### `_natype.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 144 líneas


## herramientas/exr/_libs/numpy/_core/tests/examples/cython

### `setup.py`

> Provide python-space access to the functions exposed in numpy/__init__.pxd
> for testing.

Paquetes de terceros: Cython, distutils, numpy, setuptools · Variables de entorno: ninguna · 39 líneas


## herramientas/exr/_libs/numpy/_core/tests/examples/limited_api

### `setup.py`

> Build an example package using the limited Python C API.

Paquetes de terceros: numpy, setuptools · Variables de entorno: ninguna · 24 líneas


## herramientas/exr/_libs/numpy/_core/tests

### `test__exceptions.py`

> Tests of the ._exceptions module. Primarily for exercising the __str__ methods.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 90 líneas

### `test_abc.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 54 líneas

### `test_api.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 668 líneas

### `test_argparse.py`

> Tests for the private NumPy argument parsing functionality.
> They mainly exists to ensure good test coverage without having to try the
> weirder cases on actual numpy functions but test them in one place.
> 
> The test function is defined in C to be equivalent to (errors may not always
> match exactly, and could be adjusted):
> 
>     def func(arg1, /, arg2, *, arg3):
>         i = integer(arg1)  # reproducing the 'i' parsing in Python.
>         return None

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 90 líneas

### `test_array_api_info.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 113 líneas

### `test_array_coercion.py`

> Tests for array coercion, mainly through testing `np.array` results directly.
> Note that other such tests exist, e.g., in `test_api.py` and many corner-cases
> are tested (sometimes indirectly) elsewhere.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 943 líneas

### `test_array_interface.py`

> (sin docstring)

Paquetes de terceros: array_interface_testing, numpy, pytest · Variables de entorno: ninguna · 222 líneas

### `test_arraymethod.py`

> This file tests the generic aspects of ArrayMethod.  At the time of writing
> this is private API, but when added, public API may be added here.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 85 líneas

### `test_arrayobject.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 198 líneas

### `test_arrayprint.py`

> (sin docstring)

Paquetes de terceros: hypothesis, numpy, pytest · Variables de entorno: ninguna · 1363 líneas

### `test_casting_floatingpoint_errors.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 154 líneas

### `test_casting_unittests.py`

> The tests exercise the casting machinery in a more low-level manner.
> The reason is mostly to test a new implementation of the casting machinery.
> 
> Unlike most tests in NumPy, these are closer to unit-tests rather
> than integration tests.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 970 líneas

### `test_conversion_utils.py`

> Tests for numpy/_core/src/multiarray/conversion_utils.c

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 209 líneas

### `test_cpu_dispatcher.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 48 líneas

### `test_cpu_features.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 533 líneas

### `test_custom_dtypes.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 511 líneas

### `test_cython.py`

> (sin docstring)

Paquetes de terceros: Cython, checks, cython, numpy, pytest · Variables de entorno: ninguna · 406 líneas

### `test_datetime.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 3237 líneas

### `test_defchararray.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 879 líneas

### `test_deprecations.py`

> Tests related to deprecation warnings. Also a convenient place
> to document how deprecations should eventually be turned into errors.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 511 líneas

### `test_dlpack.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 262 líneas

### `test_dtype.py`

> (sin docstring)

Paquetes de terceros: hypothesis, numpy, pytest · Variables de entorno: ninguna · 2157 líneas

### `test_einsum.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 1368 líneas

### `test_errstate.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 148 líneas

### `test_extint128.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 217 líneas

### `test_finfo.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 86 líneas

### `test_function_base.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 502 líneas

### `test_getlimits.py`

> Test functions for limits module.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 210 líneas

### `test_half.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 589 líneas

### `test_hashtable.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 156 líneas

### `test_indexerrors.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 122 líneas

### `test_indexing.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 1717 líneas

### `test_item_selection.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 178 líneas

### `test_limited_api.py`

> (sin docstring)

Paquetes de terceros: Cython, cython, limited_api_opaque, numpy, pytest · Variables de entorno: ninguna · 261 líneas

### `test_longdouble.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 370 líneas

### `test_mem_overlap.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 933 líneas

### `test_mem_policy.py`

> (sin docstring)

Paquetes de terceros: mem_policy, numpy, pytest · Variables de entorno: NUMPY_WARN_IF_NO_MEM_POLICY · 448 líneas

### `test_memmap.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 286 líneas

### `test_multiarray.py`

> (sin docstring)

Paquetes de terceros: _testbuffer, numpy, pytest · Variables de entorno: ninguna · 11663 líneas

### `test_multiprocessing.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 55 líneas

### `test_multithreading.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 750 líneas

### `test_nditer.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 3704 líneas

### `test_nep50_promotions.py`

> This file adds basic tests to test the NEP 50 style promotion compatibility
> mode.  Most of these test are likely to be simply deleted again once NEP 50
> is adopted in the main test suite.  A few may be moved elsewhere.

Paquetes de terceros: hypothesis, numpy, pytest · Variables de entorno: ninguna · 287 líneas

### `test_numeric.py`

> (sin docstring)

Paquetes de terceros: hypothesis, numpy, pytest · Variables de entorno: ninguna · 4278 líneas

### `test_numerictypes.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 640 líneas

### `test_overrides.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 800 líneas

### `test_print.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 202 líneas

### `test_protocols.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 46 líneas

### `test_records.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 609 líneas

### `test_regression.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 2672 líneas

### `test_scalar_ctors.py`

> Test the scalar constructors, which also do type-coercion

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 203 líneas

### `test_scalar_methods.py`

> Test the scalar constructors, which also do type-coercion

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 365 líneas

### `test_scalarbuffer.py`

> Test scalar buffer interface adheres to PEP 3118

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 154 líneas

### `test_scalarinherit.py`

> Test printing of scalar types.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 105 líneas

### `test_scalarmath.py`

> (sin docstring)

Paquetes de terceros: hypothesis, numpy, pytest · Variables de entorno: ninguna · 1167 líneas

### `test_scalarprint.py`

> Test printing of scalar types.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 403 líneas

### `test_shape_base.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 904 líneas

### `test_simd.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 1345 líneas

### `test_simd_module.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 105 líneas

### `test_stringdtype.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 3000 líneas

### `test_strings.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 1556 líneas

### `test_ufunc.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 3515 líneas

### `test_umath.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 5242 líneas

### `test_umath_accuracy.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 92 líneas

### `test_umath_complex.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 645 líneas

### `test_unicode.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 369 líneas


## herramientas/exr/_libs/numpy/_core

### `umath.py`

> Create the numpy._core.umath namespace for backward compatibility. In v1.16
> the multiarray and umath c-extension modules were merged into a single
> _multiarray_umath extension module. So we replicate the old namespace
> by importing from the extension module.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 59 líneas


## herramientas/exr/_libs/numpy

### `_distributor_init.py`

> Distributor init file
> 
> Distributors: you can add custom code here to support particular distributions
> of numpy.
> 
> For example, this is a good place to put any BLAS/LAPACK initialization code.
> 
> The numpy standard source distribution will not put code in this file, so you
> can safely replace this file with your own version.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 15 líneas

### `_expired_attrs_2_0.py`

> Dict of expired attributes that are discontinued since 2.0 release.
> Each item is associated with a migration note.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 78 líneas

### `_globals.py`

> Module defining global singleton classes.
> 
> This module raises a RuntimeError if an attempt to reload it is made. In that
> way the identities of the classes defined here are fixed and will remain so
> even if numpy itself is reloaded. In particular, a function like the following
> will still work correctly after numpy is reloaded::
> 
>     def foo(arg=np._NoValue):
>         if arg is np._NoValue:
>             ...
> 
> That was not the case when the singleton classes were defined in the numpy
> ``__init__.py`` file. See gh-7844 for a discussion of the reload problem that
> motivated this module.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 121 líneas


## herramientas/exr/_libs/numpy/_pyinstaller

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 0 líneas

### `hook-numpy.py`

> This hook should collect all binary files and any hidden modules that numpy
> needs.
> 
> Our (some-what inadequate) docs for writing PyInstaller hooks are kept here:
> https://pyinstaller.readthedocs.io/en/stable/hooks.html

Paquetes de terceros: PyInstaller · Variables de entorno: ninguna · 35 líneas


## herramientas/exr/_libs/numpy/_pyinstaller/tests

### `__init__.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 16 líneas

### `pyinstaller-smoke.py`

> A crude *bit of everything* smoke test to verify PyInstaller compatibility.
> 
> PyInstaller typically goes wrong by forgetting to package modules, extension
> modules or shared libraries. This script should aim to touch as many of those
> as possible in an attempt to trip a ModuleNotFoundError or a DLL load failure
> due to an uncollected resource. Missing resources are unlikely to lead to
> arithmetic errors so there's generally no need to verify any calculation's
> output - merely that it made it to the end OK. This script should not
> explicitly import any of numpy's submodules as that gives PyInstaller undue
> hints that those submodules exist and should be collected (accessing implicitly
> loaded submodules is OK).

Paquetes de terceros: numpy · Variables de entorno: ninguna · 32 líneas

### `test_pyinstaller.py`

> (sin docstring)

Paquetes de terceros: pytest · Variables de entorno: ninguna · 35 líneas


## herramientas/exr/_libs/numpy

### `_pytesttester.py`

> Pytest test running.
> 
> This module implements the ``test()`` function for NumPy modules. The usual
> boiler plate for doing that is to put the following in the module
> ``__init__.py`` file::
> 
>     from numpy._pytesttester import PytestTester
>     test = PytestTester(__name__)
>     del PytestTester
> 
> 
> Warnings filtering and other runtime settings should be dealt with in the
> ``pytest.ini`` file in the numpy repo root. The behavior of the test depends on
> whether or not that file is found as follows:
> 
> * ``pytest.ini`` is present (develop mode)
> …

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 186 líneas


## herramientas/exr/_libs/numpy/_typing

### `__init__.py`

> Private counterpart of ``numpy.typing``.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 147 líneas

### `_add_docstring.py`

> A module for creating docstrings for sphinx ``data`` domains.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 153 líneas

### `_array_like.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 92 líneas

### `_char_codes.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 156 líneas

### `_dtype_like.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 108 líneas

### `_extended_precision.py`

> A module with platform-specific extended precision
> `numpy.number` subclasses.
> 
> The subclasses are defined here (instead of ``__init__.pyi``) such
> that they can be imported conditionally via the numpy's mypy plugin.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 15 líneas

### `_nbit.py`

> A module with the precisions of platform-specific `~numpy.number`s.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 17 líneas

### `_nbit_base.py`

> A module with the precisions of generic `~numpy.number` types.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 93 líneas

### `_nested_sequence.py`

> A module containing the `_NestedSequence` protocol.

Paquetes de terceros: typing_extensions · Variables de entorno: ninguna · 85 líneas

### `_scalars.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 20 líneas

### `_shape.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 8 líneas

### `_ufunc.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 7 líneas


## herramientas/exr/_libs/numpy/_utils

### `__init__.py`

> This is a module for defining private helpers which do not depend on the
> rest of NumPy.
> 
> Everything in here must be self-contained so that it can be
> imported anywhere else without creating circular imports.
> If a utility requires the import of NumPy, it probably belongs
> in ``numpy._core``.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 95 líneas

### `_conversions.py`

> A set of methods retained from np.compat module that
> are still used across codebase.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 18 líneas

### `_inspect.py`

> Subset of inspect module from upstream python
> 
> We use this instead of upstream because upstream inspect is slow to import, and
> significantly contributes to numpy import times. Importing this copy has almost
> no overhead.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 192 líneas

### `_pep440.py`

> Utility to compare pep440 compatible version strings.
> 
> The LooseVersion and StrictVersion classes that distutils provides don't
> work; they don't recognize anything like alpha/beta/rc/dev versions.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 486 líneas


## herramientas/exr/_libs/numpy/char

### `__init__.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 31 líneas


## herramientas/exr/_libs/numpy

### `conftest.py`

> Pytest configuration and fixtures for the Numpy test suite.

Paquetes de terceros: hypothesis, numpy, pytest, pytest_run_parallel, scipy_doctest · Variables de entorno: NPY_AVAILABLE_MEM, NUMPY_EXPERIMENTAL_DTYPE_API · 249 líneas


## herramientas/exr/_libs/numpy/core

### `__init__.py`

> The `numpy.core` submodule exists solely for backward compatibility
> purposes. The original `core` was renamed to `_core` and made private.
> `numpy.core` will be removed in the future.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 33 líneas

### `_dtype.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas

### `_dtype_ctypes.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas

### `_internal.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 27 líneas

### `_multiarray_umath.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 57 líneas

### `_utils.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 21 líneas

### `arrayprint.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas

### `defchararray.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas

### `einsumfunc.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas

### `fromnumeric.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas

### `function_base.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas

### `getlimits.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas

### `multiarray.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 25 líneas

### `numeric.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 12 líneas

### `numerictypes.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas

### `overrides.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas

### `records.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas

### `shape_base.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas

### `umath.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas


## herramientas/exr/_libs/numpy/ctypeslib

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 13 líneas

### `_ctypeslib.py`

> ============================
> ``ctypes`` Utility Functions
> ============================
> 
> See Also
> --------
> load_library : Load a C library.
> ndpointer : Array restype/argtype with verification.
> as_ctypes : Create a ctypes array from an ndarray.
> as_array : Create an ndarray from a ctypes array.
> 
> References
> ----------
> .. [1] "SciPy Cookbook: ctypes", https://scipy-cookbook.readthedocs.io/items/Ctypes.html
> 
> Examples
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 603 líneas


## herramientas/exr/_libs/numpy/doc

### `ufuncs.py`

> ===================
> Universal Functions
> ===================
> 
> Ufuncs are, generally speaking, mathematical functions or operations that are
> applied element-by-element to the contents of an array. That is, the result
> in each output array element only depends on the value in the corresponding
> input array (or arrays) and on no other array elements. NumPy comes with a
> large suite of ufuncs, and scipy extends that suite substantially. The simplest
> example is the addition operator: ::
> 
>  >>> np.array([0,2,3,4]) + np.array([1,1,-1,2])
>  array([1, 3, 2, 6])
> 
> The ufunc module lists all the available ufuncs in numpy. Documentation on
> the specific ufuncs may be found in those modules. This documentation is
> …

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 138 líneas


## herramientas/exr/_libs/numpy

### `dtypes.py`

> This module is home to specific dtypes related functionality and their classes.
> For more general information about dtypes, also see `numpy.dtype` and
> :ref:`arrays.dtypes`.
> 
> Similar to the builtin ``types`` module, this submodule defines types (classes)
> that are not widely used directly.
> 
> .. versionadded:: NumPy 1.25
> 
>     The dtypes module is new in NumPy 1.25.  Previously DType classes were
>     only accessible indirectly.
> 
> 
> DType classes
> -------------
> 
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 86 líneas

### `exceptions.py`

> Exceptions and Warnings
> =======================
> 
> General exceptions used by NumPy.  Note that some exceptions may be module
> specific, such as linear algebra errors.
> 
> .. versionadded:: NumPy 1.25
> 
>     The exceptions module is new in NumPy 1.25.
> 
> .. currentmodule:: numpy.exceptions
> 
> Warnings
> --------
> .. autosummary::
>    :toctree: generated/
> …

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 246 líneas


## herramientas/exr/_libs/numpy/f2py

### `__init__.py`

> Fortran to Python Interface Generator.
> 
> Copyright 1999 -- 2011 Pearu Peterson all rights reserved.
> Copyright 2011 -- present NumPy Developers.
> Permission to use, modify, and distribute this software is given under the terms
> of the NumPy License.
> 
> NO WARRANTY IS EXPRESSED OR IMPLIED.  USE AT YOUR OWN RISK.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 80 líneas

### `__main__.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 5 líneas

### `__version__.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1 líneas


## herramientas/exr/_libs/numpy/f2py/_backends

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 6 líneas

### `_backend.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 44 líneas

### `_meson.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 244 líneas


## herramientas/exr/_libs/numpy/f2py

### `_isocbind.py`

> ISO_C_BINDING maps for f2py2e.
> Only required declarations/macros/functions will be used.
> 
> Copyright 1999 -- 2011 Pearu Peterson all rights reserved.
> Copyright 2011 -- present NumPy Developers.
> Permission to use, modify, and distribute this software is given under the
> terms of the NumPy License.
> 
> NO WARRANTY IS EXPRESSED OR IMPLIED.  USE AT YOUR OWN RISK.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 62 líneas

### `_src_pyf.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 247 líneas

### `auxfuncs.py`

> Auxiliary functions for f2py2e.
> 
> Copyright 1999 -- 2011 Pearu Peterson all rights reserved.
> Copyright 2011 -- present NumPy Developers.
> Permission to use, modify, and distribute this software is given under the
> terms of the NumPy (BSD style) LICENSE.
> 
> NO WARRANTY IS EXPRESSED OR IMPLIED.  USE AT YOUR OWN RISK.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 1005 líneas

### `capi_maps.py`

> Copyright 1999 -- 2011 Pearu Peterson all rights reserved.
> Copyright 2011 -- present NumPy Developers.
> Permission to use, modify, and distribute this software is given under the
> terms of the NumPy License.
> 
> NO WARRANTY IS EXPRESSED OR IMPLIED.  USE AT YOUR OWN RISK.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 811 líneas

### `cb_rules.py`

> Build call-back mechanism for f2py2e.
> 
> Copyright 1999 -- 2011 Pearu Peterson all rights reserved.
> Copyright 2011 -- present NumPy Developers.
> Permission to use, modify, and distribute this software is given under the
> terms of the NumPy License.
> 
> NO WARRANTY IS EXPRESSED OR IMPLIED.  USE AT YOUR OWN RISK.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 649 líneas

### `cfuncs.py`

> C declarations, CPP macros, and C functions for f2py2e.
> Only required declarations/macros/functions will be used.
> 
> Copyright 1999 -- 2011 Pearu Peterson all rights reserved.
> Copyright 2011 -- present NumPy Developers.
> Permission to use, modify, and distribute this software is given under the
> terms of the NumPy License.
> 
> NO WARRANTY IS EXPRESSED OR IMPLIED.  USE AT YOUR OWN RISK.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 1579 líneas

### `common_rules.py`

> Build common block mechanism for f2py2e.
> 
> Copyright 1999 -- 2011 Pearu Peterson all rights reserved.
> Copyright 2011 -- present NumPy Developers.
> Permission to use, modify, and distribute this software is given under the
> terms of the NumPy License
> 
> NO WARRANTY IS EXPRESSED OR IMPLIED.  USE AT YOUR OWN RISK.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 145 líneas

### `crackfortran.py`

> crackfortran --- read fortran (77,90) code and extract declaration information.
> 
> Copyright 1999 -- 2011 Pearu Peterson all rights reserved.
> Copyright 2011 -- present NumPy Developers.
> Permission to use, modify, and distribute this software is given under the
> terms of the NumPy License.
> 
> NO WARRANTY IS EXPRESSED OR IMPLIED.  USE AT YOUR OWN RISK.
> 
> 
> Usage of crackfortran:
> ======================
> Command line keys: -quiet,-verbose,-fix,-f77,-f90,-show,-h <pyffilename>
>                    -m <module name for f77 routines>,--ignore-contains
> Functions: crackfortran, crack2fortran
> The following Fortran statements/constructions are supported
> …

Paquetes de terceros: charset_normalizer · Variables de entorno: ninguna · 3727 líneas

### `diagnose.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 57 líneas

### `f2py2e.py`

> f2py2e - Fortran to Python C/API generator. 2nd Edition.
>          See __usage__ below.
> 
> Copyright 1999 -- 2011 Pearu Peterson all rights reserved.
> Copyright 2011 -- present NumPy Developers.
> Permission to use, modify, and distribute this software is given under the
> terms of the NumPy License.
> 
> NO WARRANTY IS EXPRESSED OR IMPLIED.  USE AT YOUR OWN RISK.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 755 líneas

### `f90mod_rules.py`

> Build F90 module support for f2py2e.
> 
> Copyright 1999 -- 2011 Pearu Peterson all rights reserved.
> Copyright 2011 -- present NumPy Developers.
> Permission to use, modify, and distribute this software is given under the
> terms of the NumPy License.
> 
> NO WARRANTY IS EXPRESSED OR IMPLIED.  USE AT YOUR OWN RISK.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 281 líneas

### `func2subr.py`

> Rules for building C/API module with f2py2e.
> 
> Copyright 1999 -- 2011 Pearu Peterson all rights reserved.
> Copyright 2011 -- present NumPy Developers.
> Permission to use, modify, and distribute this software is given under the
> terms of the NumPy License.
> 
> NO WARRANTY IS EXPRESSED OR IMPLIED.  USE AT YOUR OWN RISK.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 329 líneas

### `rules.py`

> Rules for building C/API module with f2py2e.
> 
> Here is a skeleton of a new wrapper function (13Dec2001):
> 
> wrapper_function(args)
>   declarations
>   get_python_arguments, say, `a' and `b'
> 
>   get_a_from_python
>   if (successful) {
> 
>     get_b_from_python
>     if (successful) {
> 
>       callfortran
>       if (successful) {
> …

Paquetes de terceros: ninguno · Variables de entorno: SOURCE_DATE_EPOCH · 1641 líneas

### `symbolic.py`

> Fortran/C symbolic expressions
> 
> References:
> - J3/21-007: Draft Fortran 202x. https://j3-fortran.org/doc/year/21/21-007.pdf
> 
> Copyright 1999 -- 2011 Pearu Peterson all rights reserved.
> Copyright 2011 -- present NumPy Developers.
> Permission to use, modify, and distribute this software is given under the
> terms of the NumPy License.
> 
> NO WARRANTY IS EXPRESSED OR IMPLIED.  USE AT YOUR OWN RISK.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 1518 líneas


## herramientas/exr/_libs/numpy/f2py/tests

### `__init__.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 16 líneas

### `test_abstract_interface.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 26 líneas

### `test_array_from_pyobj.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 732 líneas

### `test_assumed_shape.py`

> (sin docstring)

Paquetes de terceros: pytest · Variables de entorno: ninguna · 52 líneas

### `test_block_docstring.py`

> (sin docstring)

Paquetes de terceros: pytest · Variables de entorno: ninguna · 16 líneas

### `test_callback.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 262 líneas

### `test_capi_maps.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas

### `test_character.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 644 líneas

### `test_common.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 24 líneas

### `test_crackfortran.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 427 líneas

### `test_data.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 74 líneas

### `test_docs.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 66 líneas

### `test_f2cmap.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 20 líneas

### `test_f2py2e.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 1006 líneas

### `test_inplace.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 49 líneas

### `test_isoc.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 56 líneas

### `test_kind.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 53 líneas

### `test_mixed.py`

> (sin docstring)

Paquetes de terceros: pytest · Variables de entorno: ninguna · 31 líneas

### `test_modules.py`

> (sin docstring)

Paquetes de terceros: pytest · Variables de entorno: ninguna · 87 líneas

### `test_parameter.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 121 líneas

### `test_pyf_src.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 43 líneas

### `test_quoted_character.py`

> See https://github.com/numpy/numpy/pull/10676.

Paquetes de terceros: pytest · Variables de entorno: ninguna · 19 líneas

### `test_regression.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 202 líneas

### `test_return_character.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 48 líneas

### `test_return_complex.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 67 líneas

### `test_return_integer.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 55 líneas

### `test_return_logical.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 66 líneas

### `test_return_real.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 109 líneas

### `test_routines.py`

> (sin docstring)

Paquetes de terceros: pytest · Variables de entorno: ninguna · 29 líneas

### `test_semicolon_split.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 76 líneas

### `test_size.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 42 líneas

### `test_string.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 102 líneas

### `test_symbolic.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 501 líneas

### `test_value_attrspec.py`

> (sin docstring)

Paquetes de terceros: pytest · Variables de entorno: ninguna · 15 líneas

### `util.py`

> Utility functions for
> 
> - building and importing modules on test time, using a temporary location
> - detecting if compilers are present
> - determining paths to tests

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 442 líneas


## herramientas/exr/_libs/numpy/f2py

### `use_rules.py`

> Build 'use others module data' mechanism for f2py2e.
> 
> Copyright 1999 -- 2011 Pearu Peterson all rights reserved.
> Copyright 2011 -- present NumPy Developers.
> Permission to use, modify, and distribute this software is given under the
> terms of the NumPy License.
> 
> NO WARRANTY IS EXPRESSED OR IMPLIED.  USE AT YOUR OWN RISK.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 100 líneas


## herramientas/exr/_libs/numpy/fft

### `__init__.py`

> Discrete Fourier Transform
> ==========================
> 
> .. currentmodule:: numpy.fft
> 
> The SciPy module `scipy.fft` is a more comprehensive superset
> of `numpy.fft`, which includes only a basic set of routines.
> 
> Standard FFTs
> -------------
> 
> .. autosummary::
>    :toctree: generated/
> 
>    fft       Discrete Fourier transform.
>    ifft      Inverse discrete Fourier transform.
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 213 líneas

### `_helper.py`

> Discrete Fourier Transforms - _helper.py

Paquetes de terceros: numpy · Variables de entorno: ninguna · 235 líneas

### `_pocketfft.py`

> Discrete Fourier Transforms
> 
> Routines in this module:
> 
> fft(a, n=None, axis=-1, norm="backward")
> ifft(a, n=None, axis=-1, norm="backward")
> rfft(a, n=None, axis=-1, norm="backward")
> irfft(a, n=None, axis=-1, norm="backward")
> hfft(a, n=None, axis=-1, norm="backward")
> ihfft(a, n=None, axis=-1, norm="backward")
> fftn(a, s=None, axes=None, norm="backward")
> ifftn(a, s=None, axes=None, norm="backward")
> rfftn(a, s=None, axes=None, norm="backward")
> irfftn(a, s=None, axes=None, norm="backward")
> fft2(a, s=None, axes=(-2,-1), norm="backward")
> ifft2(a, s=None, axes=(-2, -1), norm="backward")
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1693 líneas


## herramientas/exr/_libs/numpy/fft/tests

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 0 líneas

### `test_helper.py`

> Test functions for fftpack.helper module
> 
> Copied from fftpack.helper by Pearu Peterson, October 2005

Paquetes de terceros: numpy · Variables de entorno: ninguna · 167 líneas

### `test_pocketfft.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 609 líneas


## herramientas/exr/_libs/numpy/lib

### `__init__.py`

> ``numpy.lib`` is mostly a space for implementing functions that don't
> belong in core or in another NumPy submodule with a clear purpose
> (e.g. ``random``, ``fft``, ``linalg``, ``ma``).
> 
> ``numpy.lib``'s private submodules contain basic functions that are used by
> other public modules and are useful to have in the main name-space.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 90 líneas

### `_array_utils_impl.py`

> Miscellaneous utils.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 62 líneas

### `_arraypad_impl.py`

> The arraypad module contains a group of functions to pad values onto the edges
> of an n-dimensional array.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 926 líneas

### `_arraysetops_impl.py`

> Set operations for arrays based on sorting.
> 
> Notes
> -----
> 
> For floating point arrays, inaccurate results may appear due to usual round-off
> and floating point comparison issues.
> 
> Speed could be gained in some operations by an implementation of
> `numpy.sort`, that can provide directly the permutation vectors, thus avoiding
> calls to `numpy.argsort`.
> 
> Original author: Robert Cimrman

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1158 líneas

### `_arrayterator_impl.py`

> A buffered iterator for big arrays.
> 
> This module solves the problem of iterating over a big file-based array
> without having to read it into memory. The `Arrayterator` class wraps
> an array object, and when iterated it will return sub-arrays with at most
> a user-specified number of elements.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 224 líneas

### `_datasource.py`

> A file interface for handling local and remote data files.
> 
> The goal of datasource is to abstract some of the file system operations
> when dealing with data files so the researcher doesn't have to know all the
> low-level details.  Through datasource, a researcher can obtain and use a
> file with one function call, regardless of location of the file.
> 
> DataSource is meant to augment standard python libraries, not replace them.
> It should work seamlessly with standard file IO operations and the os
> module.
> 
> DataSource files can originate locally or remotely:
> 
> - local files : '/home/guido/src/local/data.txt'
> - URLs (http, ftp, ...) : 'http://www.scipy.org/not/real/data.txt'
> 
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 700 líneas

### `_format_impl.py`

> Binary serialization
> 
> NPY format
> ==========
> 
> A simple format for saving numpy arrays to disk with the full
> information about them.
> 
> The ``.npy`` format is the standard binary file format in NumPy for
> persisting a *single* arbitrary NumPy array on disk. The format stores all
> of the shape and dtype information necessary to reconstruct the array
> correctly even on another machine with a different architecture.
> The format is designed to be as simple as possible while achieving
> its limited goals.
> 
> The ``.npz`` format is the standard format for persisting *multiple* NumPy
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1038 líneas

### `_function_base_impl.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 5776 líneas

### `_histograms_impl.py`

> Histogram-related functions

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1085 líneas

### `_index_tricks_impl.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1048 líneas

### `_iotools.py`

> A collection of functions designed to help I/O with ascii files.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 900 líneas

### `_nanfunctions_impl.py`

> Functions that ignore NaN.
> 
> Functions
> ---------
> 
> - `nanmin` -- minimum non-NaN value
> - `nanmax` -- maximum non-NaN value
> - `nanargmin` -- index of minimum non-NaN value
> - `nanargmax` -- index of maximum non-NaN value
> - `nansum` -- sum of non-NaN values
> - `nanprod` -- product of non-NaN values
> - `nancumsum` -- cumulative sum of non-NaN values
> - `nancumprod` -- cumulative product of non-NaN values
> - `nanmean` -- mean of non-NaN values
> - `nanvar` -- variance of non-NaN values
> - `nanstd` -- standard deviation of non-NaN values
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 2007 líneas

### `_npyio_impl.py`

> IO related functions.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 2491 líneas

### `_polynomial_impl.py`

> Functions to operate on polynomials.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1467 líneas

### `_scimath_impl.py`

> Wrapper functions to more user-friendly calling of certain math functions
> whose output data-type is different than the input data-type in certain
> domains of the input.
> 
> For example, for functions like `log` with branch cuts, the versions in this
> module provide the mathematically valid answers in the complex plane::
> 
>   >>> import math
>   >>> np.emath.log(-math.exp(1)) == (1+1j*math.pi)
>   True
> 
> Similarly, `sqrt`, other base logarithms, `power` and trig functions are
> correctly handled.  See their respective docstrings for specific examples.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 642 líneas

### `_shape_base_impl.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1247 líneas

### `_stride_tricks_impl.py`

> Utilities that manipulate strides to achieve desirable effects.
> 
> An explanation of strides can be found in the :ref:`arrays.ndarray`.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 656 líneas

### `_twodim_base_impl.py`

> Basic functions for manipulating 2d arrays

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1242 líneas

### `_type_check_impl.py`

> Automatically adapted for numpy Sep 19, 2005 by convertcode.py

Paquetes de terceros: numpy · Variables de entorno: ninguna · 714 líneas

### `_ufunclike_impl.py`

> Module of functions that are like ufuncs in acting on arrays and optionally
> storing results in an output array.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 212 líneas

### `_user_array_impl.py`

> Container class for backward compatibility with NumArray.
> 
> The user_array.container class exists for backward compatibility with NumArray
> and is not meant to be used in new code. If you need to create an array
> container class, we recommend either creating a class that wraps an ndarray
> or subclasses ndarray.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 310 líneas

### `_utils_impl.py`

> (sin docstring)

Paquetes de terceros: numpy, threadpoolctl · Variables de entorno: ninguna · 541 líneas

### `_version.py`

> Utility to compare (NumPy) version strings.
> 
> The NumpyVersion class allows properly comparing numpy version strings.
> The LooseVersion and StrictVersion classes that distutils provides don't
> work; they don't recognize anything like alpha/beta/rc/dev versions.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 153 líneas

### `array_utils.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 7 líneas

### `format.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 24 líneas

### `introspect.py`

> Introspection helper functions.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 94 líneas

### `mixins.py`

> Mixin classes for custom array types that don't inherit from ndarray.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 180 líneas

### `npyio.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 1 líneas

### `recfunctions.py`

> Collection of utilities to manipulate structured arrays.
> 
> Most of these functions were initially implemented by John Hunter for
> matplotlib.  They have been rewritten and extended for convenience.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1681 líneas

### `scimath.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 13 líneas

### `stride_tricks.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 1 líneas


## herramientas/exr/_libs/numpy/lib/tests

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 0 líneas

### `test__datasource.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 328 líneas

### `test__iotools.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 358 líneas

### `test__version.py`

> Tests for the NumpyVersion class.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 64 líneas

### `test_array_utils.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 32 líneas

### `test_arraypad.py`

> Tests for the array padding functions.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 1427 líneas

### `test_arraysetops.py`

> Test functions for 1D array set operations.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 1249 líneas

### `test_arrayterator.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 45 líneas

### `test_format.py`

> Test the .npy file format.
> 
> Set up:
> 
>     >>> import sys
>     >>> from io import BytesIO
>     >>> from numpy.lib import format
>     >>>
>     >>> scalars = [
>     ...     np.uint8,
>     ...     np.int8,
>     ...     np.uint16,
>     ...     np.int16,
>     ...     np.uint32,
>     ...     np.int32,
>     ...     np.uint64,
> …

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 1043 líneas

### `test_function_base.py`

> (sin docstring)

Paquetes de terceros: hypothesis, numpy, pytest · Variables de entorno: ninguna · 4800 líneas

### `test_histograms.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 855 líneas

### `test_index_tricks.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 703 líneas

### `test_io.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 2733 líneas

### `test_loadtxt.py`

> Tests specific to `np.loadtxt` added during the move of loadtxt to be backed
> by C code.
> These tests complement those found in `test_io.py`.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 1083 líneas

### `test_mixins.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 215 líneas

### `test_nanfunctions.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 1474 líneas

### `test_packbits.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 374 líneas

### `test_polynomial.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 333 líneas

### `test_recfunctions.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 1042 líneas

### `test_regression.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 231 líneas

### `test_shape_base.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 813 líneas

### `test_stride_tricks.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 890 líneas

### `test_twodim_base.py`

> Test functions for matrix module

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 564 líneas

### `test_type_check.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 473 líneas

### `test_ufunclike.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 121 líneas

### `test_utils.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 80 líneas


## herramientas/exr/_libs/numpy/lib

### `user_array.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 1 líneas


## herramientas/exr/_libs/numpy/linalg

### `__init__.py`

> ``numpy.linalg``
> ================
> 
> The NumPy linear algebra functions rely on BLAS and LAPACK to provide efficient
> low level implementations of standard linear algebra algorithms. Those
> libraries may be provided by NumPy itself using C versions of a subset of their
> reference implementations but, when possible, highly optimized libraries that
> take advantage of specialized processor functionality are preferred. Examples
> of such libraries are OpenBLAS, MKL (TM), and ATLAS. Because those libraries
> are multithreaded and processor dependent, environmental variables and external
> packages such as threadpoolctl may be needed to control the number of threads
> or specify the processor architecture.
> 
> - OpenBLAS: https://www.openblas.net/
> - threadpoolctl: https://github.com/joblib/threadpoolctl
> 
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 95 líneas

### `_linalg.py`

> Lite version of scipy.linalg.
> 
> Notes
> -----
> This module is a lite version of the linalg.py module in SciPy which
> contains high-level Python interface to the LAPACK library.  The lite
> version only accesses the following LAPACK functions: dgesv, zgesv,
> dgeev, zgeev, dgesdd, zgesdd, dgelsd, zgelsd, dsyevd, zheevd, dgetrf,
> zgetrf, dpotrf, zpotrf, dgeqrf, zgeqrf, zungqr, dorgqr.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 3666 líneas


## herramientas/exr/_libs/numpy/linalg/tests

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 0 líneas

### `test_deprecations.py`

> Test deprecation and future warnings.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 21 líneas

### `test_linalg.py`

> Test functions for linalg module

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 2527 líneas

### `test_regression.py`

> Test functions for linalg module

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 191 líneas


## herramientas/exr/_libs/numpy/ma

### `__init__.py`

> =============
> Masked Arrays
> =============
> 
> Arrays sometimes contain invalid or missing data.  When doing operations
> on such arrays, we wish to suppress invalid values, which is the purpose masked
> arrays fulfill (an example of typical use is given below).
> 
> For example, examine the following array:
> 
> >>> x = np.array([2, 1, 3, np.nan, 5, 2, 3, np.nan])
> 
> When we try to calculate the mean of the data, the result is undetermined:
> 
> >>> np.mean(x)
> nan
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 53 líneas

### `core.py`

> numpy.ma : a package to handle missing or invalid values.
> 
> This package was initially written for numarray by Paul F. Dubois
> at Lawrence Livermore National Laboratory.
> In 2006, the package was completely rewritten by Pierre Gerard-Marchant
> (University of Georgia) to make the MaskedArray class a subclass of ndarray,
> and to improve support of structured arrays.
> 
> 
> Copyright 1999, 2000, 2001 Regents of the University of California.
> Released for unlimited redistribution.
> 
> * Adapted for numpy_core 2005 by Travis Oliphant and (mainly) Paul Dubois.
> * Subclassing of the base `ndarray` 2006 by Pierre Gerard-Marchant
>   (pgmdevlist_AT_gmail_DOT_com)
> * Improvements suggested by Reggie Dugard (reggie_AT_merfinllc_DOT_com)
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 9019 líneas

### `extras.py`

> Masked arrays add-ons.
> 
> A collection of utilities for `numpy.ma`.
> 
> :author: Pierre Gerard-Marchant
> :contact: pierregm_at_uga_dot_edu

Paquetes de terceros: numpy · Variables de entorno: ninguna · 2266 líneas

### `mrecords.py`

> :mod:`numpy.ma..mrecords`
> 
> Defines the equivalent of :class:`numpy.recarrays` for masked arrays,
> where fields can be accessed as attributes.
> Note that :class:`numpy.ma.MaskedArray` already supports structured datatypes
> and the masking of individual fields.
> 
> .. moduleauthor:: Pierre Gerard-Marchant

Paquetes de terceros: numpy · Variables de entorno: ninguna · 739 líneas


## herramientas/exr/_libs/numpy/ma/tests

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 0 líneas

### `test_arrayobject.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 40 líneas

### `test_core.py`

> Tests suite for MaskedArray & subclassing.
> 
> :author: Pierre Gerard-Marchant
> :contact: pierregm_at_uga_dot_edu

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 6242 líneas

### `test_deprecations.py`

> Test deprecation and future warnings.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 73 líneas

### `test_extras.py`

> Tests suite for MaskedArray.
> Adapted from the original test_ma by Pierre Gerard-Marchant
> 
> :author: Pierre Gerard-Marchant
> :contact: pierregm_at_uga_dot_edu

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 1945 líneas

### `test_mrecords.py`

> Tests suite for mrecords.
> 
> :author: Pierre Gerard-Marchant
> :contact: pierregm_at_uga_dot_edu

Paquetes de terceros: numpy · Variables de entorno: ninguna · 495 líneas

### `test_old_ma.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 939 líneas

### `test_regression.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 83 líneas

### `test_subclassing.py`

> Tests suite for MaskedArray & subclassing.
> 
> :author: Pierre Gerard-Marchant
> :contact: pierregm_at_uga_dot_edu

Paquetes de terceros: numpy · Variables de entorno: ninguna · 469 líneas


## herramientas/exr/_libs/numpy/ma

### `testutils.py`

> Miscellaneous functions for testing masked arrays and subclasses
> 
> :author: Pierre Gerard-Marchant
> :contact: pierregm_at_uga_dot_edu

Paquetes de terceros: numpy · Variables de entorno: ninguna · 294 líneas


## herramientas/exr/_libs/numpy

### `matlib.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 380 líneas


## herramientas/exr/_libs/numpy/matrixlib

### `__init__.py`

> Sub-package containing the matrix class and related functions.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 12 líneas

### `defmatrix.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1117 líneas


## herramientas/exr/_libs/numpy/matrixlib/tests

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 0 líneas

### `test_defmatrix.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 475 líneas

### `test_interaction.py`

> Tests of interaction of matrix with other parts of numpy.
> 
> Note that tests with MaskedArray and linalg are done in separate files.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 360 líneas

### `test_masked_matrix.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 240 líneas

### `test_matrix_linalg.py`

> Test functions for linalg module using the matrix class.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 110 líneas

### `test_multiarray.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 17 líneas

### `test_numeric.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 18 líneas

### `test_regression.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 31 líneas


## herramientas/exr/_libs/numpy/polynomial

### `__init__.py`

> A sub-package for efficiently dealing with polynomials.
> 
> Within the documentation for this sub-package, a "finite power series,"
> i.e., a polynomial (also referred to simply as a "series") is represented
> by a 1-D numpy array of the polynomial's coefficients, ordered from lowest
> order term to highest.  For example, array([1,2,3]) represents
> ``P_0 + 2*P_1 + 3*P_2``, where P_n is the n-th order basis polynomial
> applicable to the specific module in question, e.g., `polynomial` (which
> "wraps" the "standard" basis) or `chebyshev`.  For optimal performance,
> all operations on polynomials, including evaluation at an argument, are
> implemented as operations on the coefficients.  Additional (module-specific)
> information can be found in the docstring for the module of interest.
> 
> This package provides *convenience classes* for each of six different kinds
> of polynomials:
> 
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 187 líneas

### `_polybase.py`

> Abstract base class for the various polynomial Classes.
> 
> The ABCPolyBase class provides the methods needed to implement the common API
> for the various polynomial classes. It operates as a mixin, but uses the
> abc module from the stdlib, hence it is only available for Python >= 2.6.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1191 líneas

### `chebyshev.py`

> ====================================================
> Chebyshev Series (:mod:`numpy.polynomial.chebyshev`)
> ====================================================
> 
> This module provides a number of objects (mostly functions) useful for
> dealing with Chebyshev series, including a `Chebyshev` class that
> encapsulates the usual arithmetic operations.  (General information
> on how this module represents and works with such polynomials is in the
> docstring for its "parent" sub-package, `numpy.polynomial`).
> 
> Classes
> -------
> 
> .. autosummary::
>    :toctree: generated/
> 
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 2053 líneas

### `hermite.py`

> ==============================================================
> Hermite Series, "Physicists" (:mod:`numpy.polynomial.hermite`)
> ==============================================================
> 
> This module provides a number of objects (mostly functions) useful for
> dealing with Hermite series, including a `Hermite` class that
> encapsulates the usual arithmetic operations.  (General information
> on how this module represents and works with such polynomials is in the
> docstring for its "parent" sub-package, `numpy.polynomial`).
> 
> Classes
> -------
> .. autosummary::
>    :toctree: generated/
> 
>    Hermite
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1794 líneas

### `hermite_e.py`

> ===================================================================
> HermiteE Series, "Probabilists" (:mod:`numpy.polynomial.hermite_e`)
> ===================================================================
> 
> This module provides a number of objects (mostly functions) useful for
> dealing with Hermite_e series, including a `HermiteE` class that
> encapsulates the usual arithmetic operations.  (General information
> on how this module represents and works with such polynomials is in the
> docstring for its "parent" sub-package, `numpy.polynomial`).
> 
> Classes
> -------
> .. autosummary::
>    :toctree: generated/
> 
>    HermiteE
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1692 líneas

### `laguerre.py`

> ==================================================
> Laguerre Series (:mod:`numpy.polynomial.laguerre`)
> ==================================================
> 
> This module provides a number of objects (mostly functions) useful for
> dealing with Laguerre series, including a `Laguerre` class that
> encapsulates the usual arithmetic operations.  (General information
> on how this module represents and works with such polynomials is in the
> docstring for its "parent" sub-package, `numpy.polynomial`).
> 
> Classes
> -------
> .. autosummary::
>    :toctree: generated/
> 
>    Laguerre
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1729 líneas

### `legendre.py`

> ==================================================
> Legendre Series (:mod:`numpy.polynomial.legendre`)
> ==================================================
> 
> This module provides a number of objects (mostly functions) useful for
> dealing with Legendre series, including a `Legendre` class that
> encapsulates the usual arithmetic operations.  (General information
> on how this module represents and works with such polynomials is in the
> docstring for its "parent" sub-package, `numpy.polynomial`).
> 
> Classes
> -------
> .. autosummary::
>    :toctree: generated/
> 
>     Legendre
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1655 líneas

### `polynomial.py`

> =================================================
> Power Series (:mod:`numpy.polynomial.polynomial`)
> =================================================
> 
> This module provides a number of objects (mostly functions) useful for
> dealing with polynomials, including a `Polynomial` class that
> encapsulates the usual arithmetic operations.  (General information
> on how this module represents and works with polynomial objects is in
> the docstring for its "parent" sub-package, `numpy.polynomial`).
> 
> Classes
> -------
> .. autosummary::
>    :toctree: generated/
> 
>    Polynomial
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1683 líneas

### `polyutils.py`

> Utility classes and functions for the polynomial modules.
> 
> This module provides: error and warning objects; a polynomial base class;
> and some routines used in both the `polynomial` and `chebyshev` modules.
> 
> Functions
> ---------
> 
> .. autosummary::
>    :toctree: generated/
> 
>    as_series    convert list of array_likes into 1-D arrays of common type.
>    trimseq      remove trailing zeros.
>    trimcoef     remove small trailing coefficients.
>    getdomain    return the domain appropriate for a given set of abscissae.
>    mapdomain    maps points between domains.
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 759 líneas


## herramientas/exr/_libs/numpy/polynomial/tests

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 0 líneas

### `test_chebyshev.py`

> Tests for chebyshev module.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 639 líneas

### `test_classes.py`

> Test inter-conversion of different polynomial classes.
> 
> This tests the convert and cast methods of all the polynomial classes.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 625 líneas

### `test_hermite.py`

> Tests for hermite module.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 574 líneas

### `test_hermite_e.py`

> Tests for hermite_e module.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 575 líneas

### `test_laguerre.py`

> Tests for laguerre module.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 556 líneas

### `test_legendre.py`

> Tests for legendre module.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 587 líneas

### `test_polynomial.py`

> Tests for polynomial module.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 713 líneas

### `test_polyutils.py`

> Tests for polyutils module.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 123 líneas

### `test_printing.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 562 líneas

### `test_symbol.py`

> Tests related to the ``symbol`` attribute of the ABCPolyBase class.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 217 líneas


## herramientas/exr/_libs/numpy/random

### `__init__.py`

> ========================
> Random Number Generation
> ========================
> 
> Use ``default_rng()`` to create a `Generator` and call its methods.
> 
> =============== =========================================================
> Generator
> --------------- ---------------------------------------------------------
> Generator       Class implementing all of the random number distributions
> default_rng     Default constructor for ``Generator``
> =============== =========================================================
> 
> ============================================= ===
> BitGenerator Streams that work with Generator
> --------------------------------------------- ---
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 213 líneas


## herramientas/exr/_libs/numpy/random/_examples/cffi

### `extending.py`

> Use cffi to access any of the underlying C functions from distributions.h

Paquetes de terceros: cffi, numpy · Variables de entorno: ninguna · 44 líneas

### `parse.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 53 líneas


## herramientas/exr/_libs/numpy/random/_examples/numba

### `extending.py`

> (sin docstring)

Paquetes de terceros: numba, numpy · Variables de entorno: ninguna · 86 líneas

### `extending_distributions.py`

> Building the required library in this example requires a source distribution
> of NumPy or clone of the NumPy git repository since distributions.c is not
> included in binary distributions.
> 
> On *nix, execute in numpy/random/src/distributions
> 
> export ${PYTHON_VERSION}=3.8 # Python version
> export PYTHON_INCLUDE=#path to Python's include folder, usually \
>     ${PYTHON_HOME}/include/python${PYTHON_VERSION}m
> export NUMPY_INCLUDE=#path to numpy's include folder, usually \
>     ${PYTHON_HOME}/lib/python${PYTHON_VERSION}/site-packages/numpy/_core/include
> gcc -shared -o libdistributions.so -fPIC distributions.c \
>     -I${NUMPY_INCLUDE} -I${PYTHON_INCLUDE}
> mv libdistributions.so ../../_examples/numba/
> 
> On Windows
> …

Paquetes de terceros: cffi, numba, numpy · Variables de entorno: ninguna · 67 líneas


## herramientas/exr/_libs/numpy/random

### `_pickle.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 88 líneas


## herramientas/exr/_libs/numpy/random/tests

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 0 líneas


## herramientas/exr/_libs/numpy/random/tests/data

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 0 líneas


## herramientas/exr/_libs/numpy/random/tests

### `test_direct.py`

> (sin docstring)

Paquetes de terceros: cffi, numpy, pytest · Variables de entorno: ninguna · 670 líneas

### `test_extending.py`

> (sin docstring)

Paquetes de terceros: Cython, cffi, cython, numba, numpy, pytest · Variables de entorno: ninguna · 129 líneas

### `test_generator_mt19937.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 2830 líneas

### `test_generator_mt19937_regressions.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 240 líneas

### `test_random.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 1723 líneas

### `test_randomstate.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 2107 líneas

### `test_randomstate_regression.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 249 líneas

### `test_regression.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 174 líneas

### `test_seed_sequence.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 103 líneas

### `test_smoke.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 882 líneas


## herramientas/exr/_libs/numpy/rec

### `__init__.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 2 líneas


## herramientas/exr/_libs/numpy/strings

### `__init__.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 2 líneas


## herramientas/exr/_libs/numpy/testing

### `__init__.py`

> Common test support for all numpy test scripts.
> 
> This single module should provide all the common functionality for numpy tests
> in a single location, so that test scripts can just import it and work right
> away.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 22 líneas


## herramientas/exr/_libs/numpy/testing/_private

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 0 líneas

### `extbuild.py`

> Build a c-extension module on-the-fly in tests.
> See build_and_import_extensions for usage hints

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 247 líneas

### `utils.py`

> Utility function to facilitate testing.

Paquetes de terceros: numpy, psutil, pytest, win32pdh · Variables de entorno: ninguna · 2899 líneas


## herramientas/exr/_libs/numpy/testing

### `overrides.py`

> Tools for testing implementations of __array_function__ and ufunc overrides

Paquetes de terceros: numpy · Variables de entorno: ninguna · 84 líneas

### `print_coercion_tables.py`

> Prints type-coercion tables for the built-in NumPy types

Paquetes de terceros: numpy · Variables de entorno: ninguna · 207 líneas


## herramientas/exr/_libs/numpy/testing/tests

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 0 líneas

### `test_utils.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 2147 líneas


## herramientas/exr/_libs/numpy/tests

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 0 líneas

### `test__all__.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 10 líneas

### `test_configtool.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 51 líneas

### `test_ctypeslib.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 406 líneas

### `test_lazyloading.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 35 líneas

### `test_matlib.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 59 líneas

### `test_numpy_config.py`

> Check the numpy config is valid.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 47 líneas

### `test_numpy_version.py`

> Check the numpy version is valid.
> 
> Note that a development version is marked by the presence of 'dev0' or '+'
> in the version string, all else is treated as a release. The version string
> itself is set from the output of ``git describe`` which relies on tags.
> 
> Examples
> --------
> 
> Valid Development: 1.22.0.dev0 1.22.0.dev0+5-g7999db4df2 1.22.0+5-g7999db4df2
> Valid Release: 1.21.0.rc1, 1.21.0.b1, 1.21.0
> Invalid: 1.22.0.dev, 1.22.0.dev0-5-g7999db4dfB, 1.21.0.d1, 1.21.a
> 
> Note that a release is determined by the version string, which in turn
> is controlled by the result of the ``git describe`` command.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 54 líneas

### `test_public_api.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 723 líneas

### `test_reloading.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 69 líneas

### `test_scripts.py`

> Test scripts
> 
> Test that we can run executable scripts that have been installed with numpy.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 45 líneas

### `test_warnings.py`

> Tests which scan for certain occurrences in the code, they may not find
> all of these occurrences but should catch almost all.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 81 líneas


## herramientas/exr/_libs/numpy/typing

### `__init__.py`

> ============================
> Typing (:mod:`numpy.typing`)
> ============================
> 
> .. versionadded:: 1.20
> 
> Large parts of the NumPy API have :pep:`484`-style type annotations. In
> addition a number of type aliases are available to users, most prominently
> the two below:
> 
> - `ArrayLike`: objects that can be converted to arrays
> - `DTypeLike`: objects that can be converted to dtypes
> 
> .. _typing-extensions: https://pypi.org/project/typing-extensions/
> 
> Mypy plugin
> …

Paquetes de terceros: numpy · Variables de entorno: ninguna · 225 líneas

### `mypy_plugin.py`

> A mypy_ plugin for managing a number of platform-specific annotations.
> Its functionality can be split into three distinct parts:
> 
> * Assigning the (platform-dependent) precisions of certain `~numpy.number`
>   subclasses, including the likes of `~numpy.int_`, `~numpy.intp` and
>   `~numpy.longlong`. See the documentation on
>   :ref:`scalar types <arrays.scalars.built-in>` for a comprehensive overview
>   of the affected classes. Without the plugin the precision of all relevant
>   classes will be inferred as `~typing.Any`.
> * Removing all extended-precision `~numpy.number` subclasses that are
>   unavailable for the platform in question. Most notably this includes the
>   likes of `~numpy.float128` and `~numpy.complex256`. Without the plugin *all*
>   extended-precision types will, as far as mypy is concerned, be available
>   to all platforms.
> * Assigning the (platform-dependent) precision of `~numpy.ctypeslib.c_intp`.
>   Without the plugin the type will default to `ctypes.c_int64`.
> …

Paquetes de terceros: mypy, numpy · Variables de entorno: ninguna · 200 líneas


## herramientas/exr/_libs/numpy/typing/tests

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 0 líneas


## herramientas/exr/_libs/numpy/typing/tests/data/pass

### `arithmetic.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 614 líneas

### `array_constructors.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 137 líneas

### `array_like.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 37 líneas

### `arrayprint.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 38 líneas

### `arrayterator.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 28 líneas

### `bitwise_ops.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 131 líneas

### `comparisons.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 316 líneas

### `dtype.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 58 líneas

### `einsumfunc.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 36 líneas

### `flatiter.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 26 líneas

### `fromnumeric.py`

> Tests for :mod:`numpy._core.fromnumeric`.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 272 líneas

### `index_tricks.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 62 líneas

### `lib_user_array.py`

> Based on the `if __name__ == "__main__"` test code in `lib/_user_array_impl.py`.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 22 líneas

### `lib_utils.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 19 líneas

### `lib_version.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 18 líneas

### `literal.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 52 líneas

### `ma.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 199 líneas

### `mod.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 149 líneas

### `modules.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 45 líneas

### `multiarray.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 77 líneas

### `ndarray_conversion.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 81 líneas

### `ndarray_misc.py`

> Tests for miscellaneous (non-magic) ``np.ndarray``/``np.generic`` methods.
> 
> More extensive tests are performed for the methods'
> function-based counterpart in `../from_numeric.py`.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 199 líneas

### `ndarray_shape_manipulation.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 47 líneas

### `nditer.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 4 líneas

### `numeric.py`

> Tests for :mod:`numpy._core.numeric`.
> 
> Does not include tests which fall under ``array_constructors``.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 90 líneas

### `numerictypes.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 17 líneas

### `random.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 1498 líneas

### `recfunctions.py`

> These tests are based on the doctests from `numpy/lib/recfunctions.py`.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 164 líneas

### `scalars.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 262 líneas

### `shape.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 19 líneas

### `simple.py`

> Simple expression that should pass with mypy.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 170 líneas

### `ufunc_config.py`

> Typing tests for `numpy._core._ufunc_config`.

Paquetes de terceros: numpy · Variables de entorno: ninguna · 64 líneas

### `ufunclike.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 52 líneas

### `ufuncs.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 16 líneas

### `warnings_and_errors.py`

> (sin docstring)

Paquetes de terceros: numpy · Variables de entorno: ninguna · 6 líneas


## herramientas/exr/_libs/numpy/typing/tests

### `test_isfile.py`

> (sin docstring)

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 35 líneas

### `test_runtime.py`

> Test the runtime usage of `numpy.typing`.

Paquetes de terceros: numpy, pytest · Variables de entorno: ninguna · 103 líneas

### `test_typing.py`

> (sin docstring)

Paquetes de terceros: _pytest, mypy, pytest · Variables de entorno: NUMPY_TYPING_TEST_CLEAR_CACHE · 207 líneas


## herramientas/exr/_libs/numpy

### `version.py`

> Module to expose more detailed version info for the installed `numpy`

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 11 líneas


## herramientas/exr/_libs/OpenImageIO

### `__init__.py`

> (sin docstring)

Paquetes de terceros: ninguno · Variables de entorno: OPENIMAGEIO_PYTHON_LOAD_DLLS_FROM_PATH, PATH · 50 líneas


## herramientas/exr

### `compara_generado.py`

> Compara lo que salió de ComfyUI con la entrada del lienzo: cuánto tocó de la placa (no debería tocar
> nada), cómo quedó el relleno y dónde está la costura. Sirve para saber QUÉ está fallando antes de tocar
> parámetros, en vez de adivinar.
> 
> Uso:
>   python herramientas/exr/compara_generado.py <lienzo.exr> <lienzo_mascara.png> <generado.exr> [más generados...]
> 
>   <lienzo.exr>        el archivo que entró al nodo LoadImage (montado con placa_a_comfy.py)
>   <mascara.png>       su máscara (blanco = lo que había que generar)
>   <generado.exr>      el EXR que escribió SaveImageAdvanced; se pueden pasar varios y los compara todos
> 
> Qué imprime, por generado:
>   · PLACA  → % de píxeles tocados y diferencia media/máxima. Con Postsampling debe salir 0,0 % / 0,0000;
>              si sale distinto, el flujo está tocando lo que no debe (máscara mal, o Postsampling sin pegar).
>   · RELLENO→ media/máximo del área generada. Si es ~igual que la entrada (negro puro) el modelo NO generó
>              nada: faltan pasos. Si es mucho más brillante que la placa, está inventando de más.
> …

Paquetes de terceros: cv2, numpy, placa_a_comfy · Variables de entorno: ninguna · 83 líneas

### `placa_a_comfy.py`

> Deja una placa EXR (de Premiere o de Photoshop) lista para ComfyUI: imagen float32 y lienzo 16:9 o 9:16 montado, sin recortar nada.
> 
> Los EXR que escribe Premiere (ProEXR) traen canales con nombres raros («Layer 0.R», «Remove tool
> edits.image.A») y cabeceras que ffmpeg / PyAV / OpenCV / Pillow / imageio NO saben leer; OpenImageIO
> sí (esta herramienta lo instala solo en `_libs/` la primera vez, sin tocar el python de ComfyUI).
> 
> Qué hace, en orden:
>   1. Lee la imagen APILANDO LAS CAPAS DEL ARCHIVO. Un EXR exportado desde Photoshop no está aplanado:
>      cada capa del documento es un grupo de canales («Layer 0.R/.G/.B», «Remove tool edits.…») y lo que se
>      ve es el resultado de apilarlos de abajo hacia arriba, en el orden en que el archivo los escribió.
>      Coger solo «Layer 0» devuelve la placa ORIGINAL, sin la edición. Los grupos «<capa>.image» son los
>      datos internos de una edición viva: se ignoran porque apilados dejan un parche visible. Con --capa se
>      fuerza un grupo y con --con-image se apilan también esos datos.
>   2. Quita las barras negras de letterbox si las hay (filas/columnas con media ~0 y corte duro).
>   3. Recupera los píxeles reales que Premiere dejó fuera del cuadro (el dataWindow llega más lejos
>      que el displayWindow: en Still001 había 25 px de imagen a cada lado que se habían perdido).
> …

Paquetes de terceros: OpenImageIO, PIL, cv2, numpy · Variables de entorno: COMFY_INPUT · 552 líneas


## herramientas/identidad

### `antes_despues.py`

> Tira comparativa a cuadro completo ANTES | DESPUES de dos versiones cualesquiera de unas tomas.
> 
> Sirve para cualquier fase que parte de una imagen (limpio | swap, swap | producto, version 1 | version 2).
> No mide nada: es la tira para mirar.
> 
> Uso (desde el directorio del proyecto):
>     python ../../../../herramientas/identidad/antes_despues.py --tomas T02 T04         --antes-dir TOMAS/SWAP --antes-patron "{t}_swap_v{v}.png"         --despues-dir TOMAS/PRODUCTO --despues-patron "{t}_producto_v{v}.png"
> Opciones: --tomas, --v (version de la derecha, por defecto 1), --v-antes (version de la izquierda), --ancho 380,
> --nombre (archivo _mesa_local/<nombre>.jpg). Las rutas se resuelven tambien en _mesa_local/media.
> 
> Salida: _mesa_local/<nombre>.jpg, dos columnas por toma, con rotulo.

Paquetes de terceros: PIL, cv2 · Variables de entorno: ninguna · 68 líneas

### `control_producto.py`

> Control de la PASADA DE PRODUCTO (cambiar el producto del original por el nuestro) en tomas ya swappeadas.
> 
> Mide tres cosas por toma:
> 1. QUE NO SE TOCO A LA GENTE: las caras del resultado contra las caras de su base (el swap aprobado). Tienen que
>    salir identicas (>= 0,60) y en el mismo numero y sitio. Si baja, el modelo rehizo a la persona: se rechaza.
> 2. QUE EL PRODUCTO CAMBIO DE VERDAD: fraction de pixeles en la banda de rojo cayena (matiz 0-12 o 168-179,
>    saturacion alta) antes y despues. Subir es la senal de que el paquete ya es del color de marca.
> 3. EL TEXTO DEL PAQUETE: recorte ampliado de la mayor mancha roja del cuadro, para LEER el texto a zoom (Nano
>    rompe la letra pequeña: "salud" -> "solud"). Se mira, no se mide.
> 
> Lee las tarjetas de la mesa (que son las que dicen de donde sale cada toma).
> 
> Uso (desde el directorio del proyecto):
>     python ../../../../herramientas/identidad/control_producto.py --tarjetas "P_T*" --v 1
> Opciones: --tarjetas, --v, --base-dir/--base-patron ("{t}_swap_v{v}.png") y --base (version del swap),
> --out-dir/--out-patron ("{t}_producto_v{v}.png"), --json, --tira, --zoom.
> …

Paquetes de terceros: PIL, censo_identidades, cv2, numpy · Variables de entorno: ninguna · 160 líneas

### `control_swap.py`

> Control de los SWAPS DE PERSONAJE de una tanda de tomas: cara por cara, contra el retrato asignado.
> 
> Que comprueba, con los mismos umbrales del censo del reparto (YuNet + SFace, modo cosine):
>   (a) IDENTIDAD: la cara que ha salido tiene que parecerse al retrato MUCHO mas de lo que se parecia la del
>       original. Umbral oficial 0,3636; por encima de 0,49 se considera la misma persona.
>   (b) ENCUADRE: posicion y tamano de cada cara contra su fotograma base (la persona no se mueve).
>   (c) CENSO: mismo numero de personas antes y despues.
> 
> Lee las tarjetas de la mesa del proyecto (_mesa_local/items), que son las que llevan el retrato en sus refs:
> por eso el guion de tomas y la identidad salen de la mesa, no de una lista a mano.
> 
> Uso (desde el directorio del proyecto, p. ej. trabajo/videos/cayenne/V28/):
>     python ../../../../herramientas/identidad/control_swap.py --tarjetas "S_T*" --v 1
>     python .../control_swap.py --otros T07=2          # una toma con version distinta
>     python .../control_swap.py --sin-tira              # solo numeros
> 
> …

Paquetes de terceros: PIL, censo_identidades, cv2 · Variables de entorno: ninguna · 154 líneas

### `identidad.py`

> Tira de identidad por toma: RETRATO | cara del fotograma base | cara del resultado, recortadas y ampliadas.
> 
> Es para juzgar a ojo si el swap de personaje ha puesto la identidad correcta. Los numeros (similitud SFace,
> encuadre, censo) los da control_swap.py; esto es lo que se le ensena al director.
> 
> Uso (desde el directorio del proyecto):
>     python ../../../../herramientas/identidad/identidad.py --tarjetas "S_T*" --v 1 --nombre caras_swap
> Opciones: --tarjetas (glob de _mesa_local/items), --v, --solo T02 T03, --swap-dir/--swap-patron,
> --base-dir/--base-patron y --base, --retrato-patron "res/", --ancho (recorte, por defecto 300), --nombre.
> 
> Salida: _mesa_local/<nombre>.jpg (una fila por toma: retrato(s), caras del base, caras del resultado) y por
> consola cuantas tomas y columnas hay.

Paquetes de terceros: PIL, censo_identidades, cv2 · Variables de entorno: ninguna · 109 líneas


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

### `klein3_editar_frame.py`

> FLUX 3 Image Klein (base INT8) por la API de ComfyUI local: edicion con referencias y cajas de posicion.
> 
> Uso (python_embeded de ComfyUI, con ComfyUI abierto en 127.0.0.1:8188):
>   python klein3_editar_frame.py --imagen REF0.png [REF1.png ...] --prompt "... <ref_image_0> ... <obj_1> ..."
>       --cajas '[{"desc":"...","bbox":[ymin,xmin,ymax,xmax]}]' --w 896 --h 1600 --pasos 30 --semilla 1 --salida SALIDA.png
> 
> - Las referencias se citan en el prompt como <ref_image_0>, <ref_image_1>... y las cajas como <obj_1>, <obj_2>...
> - bbox en rejilla 0-1000 con orden [ymin, xmin, ymax, xmax] (formato de CreateBoundingBoxes).
> - Necesita flux3-image-klein-base-int8-convrot, qwen3vl_4b_int8_convrot (tipo flux3) y flux2-vae en los modelos de ComfyUI.
> - Licencia FLUX Kommunity (gratis por debajo de 5 M USD de ingresos anuales; por encima decide DROP).

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 61 líneas

### `klein_editar_frame.py`

> Edita un fotograma con Flux 2 Klein 9B (fp8) en el ComfyUI local, sin abrir la interfaz.
> 
> Es el flujo "1a Image Edit" de Anton en formato API: una imagen de referencia + un prompt de
> edición (por ejemplo, quitar personajes). La salida se guarda en la carpeta que se indique y
> también queda en ComfyUI/output con el prefijo "claude_klein".
> 
> Uso (con el Python de ComfyUI, y ComfyUI ya arrancado en 127.0.0.1:8188):
> 
>     python klein_editar_frame.py --imagen T04.png --salida T04_limpio.png         --prompt "Remove both people ..." [--semilla 1] [--megapixeles 2.0] [--pasos 6]         [--lora Flux2-Klein-9B-consistency-V2.safetensors:0.8]
> 
> Klein 9B es de uso NO comercial: solo para pruebas de flujo, no para anuncios sin permiso de DROP.
> No guarda claves ni toca los ficheros de entrada de Anton: sube una copia con prefijo "claude_".

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 112 líneas

### `nkd_klein3_generar.py`

> FLUX 3 Image Klein base con los nodos NKD reales (Presampling/Postsampling) por la API de ComfyUI local.
> 
> Uso (python_embeded de ComfyUI, con ComfyUI abierto en 127.0.0.1:8188):
>   python nkd_klein3_generar.py especificacion.json SEMILLA salida.png
> 
> especificacion.json:
>   {"refs": ["ref0.png", "ref1.png", ...],      # <ref_image_0>, <ref_image_1>...
>    "caption": "prompt con <ref_image_0> y <id> de cada caja",
>    "state": {"elements": [{"id": "puerta_1", "kind": "new", "ref": null, "desc": "...", "src": null,
>                            "tgt": [arriba, izquierda, abajo, derecha]}]},   # rejilla 0-1000, sin fuente = kind "new"
>    "mp": 1.4, "steps": 30,
>    "mask": "mascara.png", "resize": false, "mask_expand": 16, "mask_blur": 8, "inpaint_blend": 0.3}   # opcional: inpainting (blanco = se rehace)
> 
> - Guia 3,5, euler, simple, formato 9:16 y 1,4 MP por defecto (ajustar en el codigo si hace falta otro formato).
> - Necesita flux3-image-klein-base-int8-convrot, qwen3vl_4b_int8_convrot (tipo flux3) y flux2-vae.
> - Inpainting de detalles: pasar "mask" y dejar "elements" VACIO (las cajas estorban en el prompt) con un prompt corto.
> …

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 76 líneas

### `paquete_cayenne.py`

> Paquete de CAYENNE PEPPER (Selvia) en un fotograma: UNA pasada de Nano Banana 2.1 que sustituye en el mismo sitio el envase/capsulas
> de la competencia por el paquete rojo de Cayenne y capsulas ROJO INTENSO. Version de paquete_estandar.py con las referencias de Cayenne
> (trabajo/EMPAQUE_NUEVO/Cayena Pepper/), NUNCA las del Selvia antiparasitario.
> 
> Uso (desde la carpeta del video, p. ej. trabajo/videos/cayenne/V8):
>     python ../../../../herramientas/imagen/paquete_cayenne.py --frames REEMPLAZOS/frames --descs REEMPLAZOS/descs.json --out REEMPLAZOS/stills
>       -> escribe REEMPLAZOS/jobs_stills.json (kind image, 9:16, 2K). Luego:
>     python ../../../../.claude/skills/drama-ad-machine/scripts/gemini_run.py --preflight --jobs REEMPLAZOS/jobs_stills.json
>     python ../../../../.claude/skills/drama-ad-machine/scripts/gemini_run.py --jobs REEMPLAZOS/jobs_stills.json
> descs.json: {"55": "el pack de pie en el centro...", ...} (que hay que sustituir y donde). Frames: <frames>/<plano>.png (primer fotograma del plano).
> Refs: imagen 1 = el fotograma; 2 = paquete + capsulas rojas (estudio.png); 3 = paquete en mano (escala real).
> ANTES DE ENSENAR: escala, que no parezca pegatina, texto grande legible (Selvia. / Pimienta de Cayena), capsulas rojo intenso translucido, cero marca de la competencia.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 33 líneas

### `paquete_en_mano.py`

> Paquete de Cayenne (o el que se pase) EN LA MANO frente a una caja de carton, estilo foto de movil, en varias
> perspectivas y tamanos, a 4K 9:16. Parte del render frontal del paquete (recortado) como unica referencia.
> 
> Uso (desde la raiz del repo creative):
>   python herramientas/imagen/paquete_en_mano.py --pack "trabajo/EMPAQUE_NUEVO/Cayena Pepper/image.png"       --caja 380,755,1295,2175 --salida "trabajo/EMPAQUE_NUEVO/Cayena Pepper/en_mano" [--vistas frente,tres_cuartos,cerca,lejos]
> --caja = x0,y0,x1,y1 del paquete dentro de la imagen (px). Clave GEMINI_API_KEY del .env. No hay cara trasera: no se inventan vistas de espalda.

Paquetes de terceros: PIL · Variables de entorno: ninguna · 33 líneas

### `paquete_estandar.py`

> RECETA ESTANDAR del paquete de Selvia en una toma (la de V611, aprobada casi siempre a la primera): UNA pasada de Nano Banana 2.1 que SUSTITUYE
> en el mismo sitio el envase de la competencia por el paquete de Selvia, con la misma orientacion y perspectiva, el tamano real (15 x 25 cm), el enfoque,
> la luz y el grano de lo que esta a su misma distancia. No se quita y se pone en otro lado: eso rompe la escala y da aspecto de pegatina.
> 
> Uso (desde el proyecto, con el frame del swap aprobado):
>     python <repo>\herramientas\imagen\paquete_estandar.py --frame TOMAS/SWAP/T26_swap_v2.png --out TOMAS/PAQUETE/T26_paq_v1.png \
>         --desc "bote de Sabel (Black Seed Oil) que sostiene en alto con la mano derecha, junto a su cara" [--color-ref ruta] [--mano "la mano lleva guante rosa"]
>     luego: python <repo>\.claude\skills\drama-ad-machine\scripts\gemini_run.py --jobs jobs_paquete.json
> Refs fijas (imagen 2 y 3): trabajo/videos/V565/ENV/paquete_selvia.png y trabajo/EMPAQUE_NUEVO/Packagae-etiquete.jpg. Imagen 4 opcional: un paquete ya aprobado de la misma escena (color y luz).
> ANTES DE ENSEÑAR: escala (alto del paquete ~ alto de una cabeza; mas grande = mal), volumen/sombras (no pegatina), mano que agarra, texto grande legible.
> Todo intento, bueno o malo, se registra en la mesa.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 27 líneas

### `relight_paquete_4k.py`

> Re-ilumina un render de paquete a 4K con Nano Banana (Gemini), conservando todos los detalles del paquete.
> 
> Uso (desde la raiz del repo creative):
>   python herramientas/imagen/relight_paquete_4k.py --imagen "trabajo/EMPAQUE_NUEVO/Cayena Pepper/image.png"       --salida "trabajo/EMPAQUE_NUEVO/Cayena Pepper/render_4k" --luces ventana,estudio [--producto "Selvia Cayenne Pepper"]
> Genera <salida>/<luz>.png (9:16, 4K) y jobs.json. Clave GEMINI_API_KEY del .env (nunca se imprime).
> Luego se comprueba el texto del paquete contra el original antes de dar nada por bueno.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 24 líneas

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

### `acting_por_escena.py`

> Pasada de ACTING con Gemini (ve el video con audio): una pasada general sobre el original entero y una pasada por escena (plano).
> Uso (desde la raiz del repo creative):
>   python herramientas/omni/acting_por_escena.py --ref <original.mp4> --shots <shots.json> --guion <Guion - Vxxx.docx> --out <carpeta> --frases "P00=1-2,P01=3-7,..." [--modelo gemini-3.5-flash] [--solo general|escenas] [--planos P00,P03]
> Salida: <out>/general.md y <out>/P##.md. Clave GEMINI_API_KEY de .env (no se imprime). Coste: unos miles de tokens por clip (centavos).
> shots.json = lista "shots" con from/to en segundos (como el del inpainting).

Paquetes de terceros: requests · Variables de entorno: ninguna · 55 líneas

### `alargar_toma.py`

> Cambia la duración con la que se genera una toma (sin tocar el corte real del montaje).
> 
> Para qué: cuando una toma no sale porque "son muchas acciones para el tiempo que tiene", la solución es dar aire al
> motor y cortar después en Premiere. Este script sube `duracion` en la tarjeta y en su spec (eso es lo que lee
> `generar_tomas.py`), y **guarda el corte real** en `corte_real_s` para que al montar se sepa hasta dónde hay que
> recortar. No toca `mapa_guion_cortes.json`: el corte real manda en el montaje.
> 
> `generar_tomas.py` redondea hacia arriba y admite 3-15 s. El coste se calcula con su misma tarifa (0,07 USD/s a 720p)
> y se imprime antes y después.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>/herramientas/omni/alargar_toma.py --id V_T01 --duracion 8
>     python .../alargar_toma.py --id V_T01 --duracion 8 --motivo "Anton 18 dic: muchas acciones para 4,8 s"
>     python .../alargar_toma.py --id V_T01            # solo informa de qué hay ahora
> Con la mesa abierta empuja el cambio por su API y lo verifica. Para volver al corte real: --duracion <corte_real_s>.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 97 líneas

### `blinda_moderacion.py`

> Añade a una tarjeta el bloque «Contexto de la escena» para pasar la moderación de Omni.
> 
> Cuándo se usa: Omni devuelve `Input blocked: ... sensitive words that violate Google's Generative AI Prohibited Use
> policy`. Con V28 T03 (18 dic) el disparador casi seguro es la línea «Puta madre.» del guion (el modelo no sabe que es
> una exclamación de asombro entre una pareja y lee la palabra suelta). El bloqueo **no se cobra**, así que intentar con
> el contexto blindado es gratis.
> 
> Qué hace: no cambia ni una palabra del diálogo ni de la coreografía. Añade, justo antes del bloque de Cámara, un párrafo
> que declara el registro de la escena: quién habla, que lo que dice es conversación normal entre dos adultos, que las
> exclamaciones son de asombro/divertidas y no insultos ni contenido sexual, y que no hay desnudos ni nada adulto.
> 
> Si aun así bloquea, la vía es Seedance 2.5 Pro por Magnific con el frame aprobado (norma de Anton, 25 nov:
> `docs/anexo_reglas/norma-planos-complejos-seedance.md`), y eso se confirma con él porque gasta créditos.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>/herramientas/omni/blinda_moderacion.py --id V_T03         --registro "una pareja casada, de broma, en un ascensor"         --nota "las dos frases son broma entre matrimonio; 'Puta madre' es una exclamación de asombro, no un insulto ni una palabra referida a nadie"
> …

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 69 líneas

### `check_prompt_lineas.py`

> Mesa de prompts - CHEQUEO DE LÍNEAS: que el prompt de cada toma diga exactamente las frases del guion.
> 
> Por qué existe: al escribir un prompt es fácil poner de memoria una variante de la línea en la sección `Voces`.
> Las líneas que mandan están en `mapa_guion_cortes.json` (campo `frases[].nuestro`), y son las que la mesa siembra
> en la tarjeta como `dialogo`. Este chequeo compara las dos cosas y saca las tarjetas donde el prompt dice otra cosa,
> con la línea que falta y la que aparece en su lugar.
> 
> Lee:  `mapa_guion_cortes.json` y `_mesa_local/items/V_T*.json` del proyecto actual.
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>\herramientas\omni\check_prompt_lineas.py            # todas las tarjetas
>     python <repo>\herramientas\omni\check_prompt_lineas.py T05 T09    # solo esas
>     python <repo>\herramientas\omni\check_prompt_lineas.py --campo prompt_final
> Salida: por tarjeta, OK o las líneas del guion que NO están en el prompt + las frases entre comillas del prompt que
> no están en el guion (variantes inventadas). No escribe nada en los ficheros.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 88 líneas

### `coreo_tomas.py`

> Convierte el bloque «Eventos, con estos tiempos:» de una tarjeta en `Coreografía:` (sin tiempos).
> 
> De dónde sale: V28 T01 (18 dic). Anton: «no pongas segundos a cada acción porque eso también provoca confusión».
> El texto del prompt se conserva (son frases ya aprobadas); lo que se cambia es la FORMA: cada acción pasa a su propia
> línea, en orden, encadenada con las demás, y los `0,0-1,5 s` desaparecen. El bloque de miradas y el de cámara no se tocan.
> 
> Además, si la toma tiene dos personas y un objeto que pasa de una a otra, añade el reparto de manos por su TRABAJO
> (LA MANO DE LA CÁPSULA / LA MANO DE LA TAZA) y el bloque «Lo que NO pasa en esta toma». Es lo que cerró el acting de T01:
> «su mano izquierda» / «esa misma mano» no ancla nada; «LA MANO DE LA CÁPSULA» sí.
> 
> `--plan` no escribe nada: imprime, por toma, cuántas acciones tiene y los segundos que harían falta para caber
> (1,5 s por acción: lo que midió T01, que con 4,8 s y 6 acciones siempre sacrificaba una, y con 8 s las sacó todas).
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>/herramientas/omni/coreo_tomas.py --plan
>     python <repo>/herramientas/omni/coreo_tomas.py --ids V_T02 V_T03
> …

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 141 líneas

### `fija_refs_frame.py`

> Comprueba y, si falta, coloca el FOTOGRAMA APROBADO como imagen 1 de las tarjetas de toma.
> 
> Fija el error que más caro sale al generar: si la tarjeta de vídeo no lleva el fotograma entre sus
> referencias, el motor (Omni / Seedance) inventa otro decorado, otra ropa y otro encuadre a partir de
> los retratos y del texto, y la toma no se parece a la referencia. `REGLAS_PROMPT_OMNI.md` §2 lo deja
> claro: imagen 1 = fotograma inicial exacto; los retratos van después, «solo rasgos, piel y pelo».
> 
> Hace dos cosas:
> 1. Busca el fotograma de cada toma por un orden de patrones (primo la versión con producto, después
>    la del cambio de personaje) y, si la tarjeta no lo tiene ya, lo pone como primera referencia.
> 2. Comprueba que la numeración «imagen 1 / imagen 2 / imagen 3» que escribe el prompt coincide con
>    el orden real de las referencias. Si no coincide, lo avisa: el prompt está mandando el retrato al
>    sitio del fotograma.
> 
> Uso (desde la carpeta del proyecto, p. ej. trabajo/videos/cayenne/V28/):
>     python ../../../../herramientas/artefactos/mesa_de_prompts/fija_refs_frame.py --dry
> …

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 135 líneas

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

### `marca_aprobado.py`

> Marca una tirada como APROBADA (o corregir) en la mesa, leyendo la tarjeta VIVA y escribiendo por su API.
> 
> Por qué existe: con la mesa abierta, aprobar desde el chat no puede hacerse editando el fichero de la tarjeta (la mesa
> pinta lo que tiene en memoria y la última escritura gana). Este script lee la tarjeta en `/api/state`, cambia SOLO el
> `estado` de la tirada indicada y lo devuelve por `POST /api/doc/items/<id>`, después de verificarlo releyendo.
> 
> `--revuelve-prompt DESDE_V`: vuelve al prompt que realmente se usó en esa tirada (lo que la mesa guardó en su
> resultado). Se usa cuando un arreglo empeoró la toma y se decide quedarse con la versión buena: sin esto, la tarjeta
> quedaría con el prompt que ya no se usa y el siguiente que la abra la vuelve a estropear.
> 
> No toca nada más: ni el texto del prompt, ni los refs, ni otras tiradas.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>/herramientas/omni/marca_aprobado.py --id V_T02 --v 1
>     python <repo>/herramientas/omni/marca_aprobado.py --id V_T06 --v 1 --otra-v 2 --otra-estado corregir \
>         --motivo "Anton 18 dic: la v1 enseñaba cuatro dedos, la v2 trae un microcorte" --revuelve-prompt 1
> …

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 117 líneas

### `preparar_tomas.py`

> Prepara los prompts de las tomas de Omni (drama-ad-machine + ESTRATEGIA VALIDADA de Lino del 14 nov, V462/FLOW/_ESPEC_estrategia.md) de TODOS los planos de un clon IA Drama.
> uso (desde la raiz del repo): python preparar_tomas.py V561 [primero=1] [ultimo=999]
>   Lee MAPA_FINAL/MAPA_FINAL_<V>.json (imagen final = primer fotograma). Un modelo de Gemini que VE la imagen escribe en ingles personajes (edad, pelo, ropa), anclas y guion de eventos
>   (sin nombres, sin palabras que la politica rechaza, linea de CONTEXTO benigna antes de cada frase citada, sin gestos atados a palabras) y se ensambla el prompt con
>   Duration / Single continuous shot / References / Characters / Place and anchors / Props / Event script / Emotion / Voices / Sound / Consistency.
>   Salida: trabajo/videos/<V>/TOMAS/jobs_<plano>.json, prompts/<plano>.txt y <plano>.expect.txt (frases habladas para qc.py). Cache en TOMAS/_texto.json (borrar para rehacer).

Paquetes de terceros: PIL · Variables de entorno: ninguna · 146 líneas

### `prompt_omni_gemini.py`

> Escribe el mejor prompt posible para Omni 1.6 usando Gemini, con el CLIP ORIGINAL delante.
> 
> Por qué existe: cuando una toma con objetos no sale (V28 T01: la mano que recibe la cápsula no es la
> que la lleva a la boca), reescribir el prompt desde cero es adivinar. Gemini es el modelo de la misma
> familia que Omni y ve el vídeo con su audio: puede leer CÓMO resuelve el original la acción (desde
> dónde se ve, qué lo tapa, qué mano hace qué) y escribir el prompt en el formato que su propio motor
> entiende. Este script no decide nada: entrega el prompt a la mesa para que el director lo apruebe.
> 
> Qué le manda, junto al clip original (con audio):
>   - el fotograma inicial aprobado y los retratos del reparto (para que el prompt describa lo que de
>     verdad va a entrar en el motor, y no invente ropa ni objetos)
>   - las líneas exactas del guion de esa toma (mapa_guion_cortes.json), la duración real del corte y
>     el acting de nuestro guion
>   - el criterio de la mesa: `REGLAS_PROMPT_OMNI.md` (entero) y `_mesa_local/criterio_proyecto.md`
>   - lo que ya falló en las tiradas anteriores (intentos de la tarjeta), para que no lo repita
>   - si se pasa --video, lo que GENERAMOS nosotros: lo compara con el original y corrige sobre lo que
> …

Paquetes de terceros: ninguno · Variables de entorno: GEMINI_API_KEY, MESA_VISOR_MODELO · 302 líneas

### `push_tarjeta_api.py`

> Empuja a la mesa (por su API) campos que se han escrito en el disco de la tarjeta.
> 
> Para usar DESPUÉS de cualquier parche que escriba `_mesa_local/items/V_T*.json` a mano con la mesa abierta. Motivo: la
> mesa pinta y guarda lo que tiene en memoria (`POST /api/doc/items/<id>`); si otro proceso escribe el fichero mientras
> el servidor está vivo, la última escritura gana y el prompt nuevo puede desaparecer de la página (o el prompt viejo
> volver). Esto manda el valor del disco a la API y después **verifica** releyendo `/api/state`.
> 
> No inventa nada: solo copia los campos que le passes, tal cual están en el disco.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>/herramientas/omni/push_tarjeta_api.py --id V_T01 --campos prompt_es
>     python .../push_tarjeta_api.py --id V_T01 --campos prompt_es refs        # varios campos
>     python .../push_tarjeta_api.py --id V_T01 --campos prompt_es --secar     # también escribe su spec seed_video
> Con la mesa cerrada avisa y no hace nada (el disco ya es la fuente). Después, en la página abierta: Ctrl+F5.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 77 líneas

### `registra_toma.py`

> Vuelve a registrar una toma ya generada en su tarjeta de la mesa (y avisa por qué la mesa no la pinta).
> 
> Pasó en V28 con T01 v3: `generar_tomas.py` terminó bien (`TAKES/T01_v3.mp4` y su STT están), pero la tarjeta
> `_mesa_local/items/V_T01.json` se quedó con solo v1 y v2, y Anton no lo veía en la mesa. La razón: la mesa escribe
> sus tarjetas por su API (`POST /api/doc/items/<id>`), y cuando un fichero de tarjeta se escribe a mano mientras el
> servidor está abierto, la última escritura gana y el resultado registrado por la mesa se pierde.
> 
> Esta herramienta no genera nada: lee lo que ya está en el proyecto y lo vuelve a registrar.
> 
>   - la salida y su resolución: `TAKES/_jobs/<T>_v<N>.json`
>   - el coste, con la misma tarifa de `generar_tomas.py` (0,07 USD/s a 720p)
>   - el prompt que se envió: el del job (si no, el `prompt_es` de la tarjeta)
>   - el estado: `pendiente` (lo aprueba el director mirando; nunca lo pone esta herramienta)
> 
> Escribe por la API de la mesa si responde (para que la página y el disco queden iguales) y si no, escribe la tarjeta
> directamente. Después comprueba volviendo a leer. Con el servidor abierto y la página ya pintada, puede hacer falta
> …

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 139 líneas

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

### `cuerpos_desde_transcripcion.py`

> Une el GUION con una transcripción palabra a palabra y saca los CUES de subtítulo con sus tiempos reales.
> 
> Para qué existe: el audio y el guion nunca salen idénticos (un `TRPV1` que suena «TRP uno», un «Selvia» que se oye
> «Serbia», una palabra que el STT se salta). Este script **no cambia el texto**: el texto es el guion, partido en los
> bloques que van a pantalla (1-2 líneas, como los muestra el original); los TIEMPOS son los de la transcripción. Cada cue
> lleva el `cy` de su corte (el original sube y baja la caja: `subs/cy_por_corte.json`).
> 
> Ajusta (no opcional): si una palabra del guion no está en el audio se interpola entre las vecinas válidas y se AVISA con
> lo que se oía en ese hueco, para comprobar si era el STT o falta en el montaje. Las palabras de la transcripción que
> sobran se listan. Los subtítulos empiezan CON el audio: al fotograma, hacia arriba, nunca antes de la palabra. Después de
> este script va `video/subs_cajas_original_mov.py` (pinta con estos tiempos). Si tus cues NO vienen ya separados por corte
> (solo la transcripción), pasa antes `premiere/cortar_por_cortes.py`.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>/herramientas/premiere/cuerpos_desde_transcripcion.py         --guion-cortes subs/partido_guion.json --stt "I:/.../01_INSUMOS/V28_USA_ANTON.json"         --cortes subs/cortes_secuencia.json --cy subs/cy_por_corte.json         --salida subs/V28_USA_ANTON_cues.json --informe subs/V28_cues_INFORME.txt --fps 24
> 
> …

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 191 líneas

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

### `transcribir_clips_vs_guion.py`

> Transcribe clips con ElevenLabs STT (scribe_v1, es) y los casa con las frases del guion.
> Uso: python herramientas/qc/transcribir_clips_vs_guion.py <carpeta_clips> <guion.docx> [salida.json]
> La clave se lee de la variable de usuario ELEVENLABS_API_KEY (o .env) en el momento de usarla. Cuesta unos centavos.

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 37 líneas


## herramientas/referencia

### `censo_identidades.py`

> REFERENCIA - CENSO DE PERSONAS de un original: cuanta gente hay en cada plano y quien es quien.
> 
> Dos modos, ambos midiendo (YuNet detecta las caras, SFace las compara):
> 
> 1) CENSO (por defecto). Sobre un fotograma por plano: cuantas caras hay en cada plano (principal y
>    secundarias, con su tamano en pixeles), matriz de similitud entre la cara principal de cada plano,
>    y agrupacion con dos umbrales. Cierra el reparto antes de sembrar retratos o swaps.
>    python <repo>/herramientas/referencia/censo_identidades.py --frames STILLS/base_raw --desde 1 --hasta 17 \
>           [--json _mesa_local/censo.json] [--tira-primarias _mesa_local/tira_primarias.jpg] \
>           [--tira-secundarias _mesa_local/tira_secundarias.jpg] [--umbral-estricto 0.50]
> 
> 2) COMPARA (un grupo de planos, con TODOS sus frames candidatos). Responde «esta persona del plano X
>    es la misma del plano Y?» con el max y la media sobre todas las parejas de caras de varios
>    fotogramas, mas una tira grande para mirar.
>    python .../censo_identidades.py --compara 5 6 8 15 16 [--candidatos STILLS/candidatos] \
>           [--json _mesa_local/compara.json]
> …

Paquetes de terceros: PIL, cv2, uso_log · Variables de entorno: ninguna · 272 líneas

### `cortes_internos.py`

> Referencia - comprueba si los cortes que hay DENTRO del fichero de referencia coinciden con los cortes que
> dice el director (su mapa de tomas), y si algún clip suyo contiene dos planos del original.
> 
> Dos cosas distintas que se confunden: los cortes de la secuencia de Premiere y los cortes que ya trae el video
> compilado de la competencia. Este script lee el fichero frame a frame y mide el cambio de color (HSV) entre
> frames consecutivos: los cortes duros disparan 0,20-0,30; un cambio de la caja de subtitulo o un gesto grande
> dispara 0,10-0,16. Eso es lo que infla un detector automatico de planos (en V28 dio 3 cortes falsos: los
> cambios de subtitulo dentro de tres selfies).
> 
> Uso (desde el proyecto, con el mapa de cortes en cortes_premiere.json y el video en REF/):
>     python <repo>\herramientas\referencia\cortes_internos.py [umbral=0.10]
>     python <repo>\herramientas\referencia\cortes_internos.py --video REF/V28_Reference.mp4 --cortes cortes_premiere.json
>     python <repo>\herramientas\referencia\cortes_internos.py --top 40          # solo la tabla de cambios
> 
> `cortes_premiere.json` puede ser {"inicios": [...], "fin": ...} o una lista de {"ini","fin"} / {"t":...}.
> Sale por consola: los top cambios, cada corte detectado con su fuerza y si es un corte del director o un corte
> …

Paquetes de terceros: PIL, cv2, numpy, uso_log · Variables de entorno: ninguna · 146 líneas

### `encaja_fuente.py`

> Busca qué fuente de este PC reproduce un rótulo QUEMADO del original (mide el rótulo y puntúa candidatos).
> 
> Para qué sirve: antes de clonar los gráficos de un anuncio hay que saber con qué letra está hecho el original (tamaño y
> familia). Con el TEXTO del rótulo (se lee del `.srt` del original o lo da el usuario) y un fotograma donde aparece, este
> script mide la tinta real del rótulo (ancho y alto de cada línea) y prueba las fuentes instaladas buscando la que da las
> mismas medidas **No se adivina**: si el texto no es el que hay en la imagen, el resultado es basura: se comprueba
> mirando el fotograma.
> 
> Mide solo tinta de alto contraste: para subtítulos en caja blanca usa `--tipo oscuro` (tinta oscura sobre caja clara) y
> para tarjetas de color `--tipo claro` (tinta clara sobre relleno de color). La banda (`--banda ini,fin` en tanto por
> ciento de la altura) acota dónde buscar, igual que `referencia/medir_caja.py`.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>/herramientas/referencia/encaja_fuente.py STILLS/refs_rotulos/T01_50.png         --banda 0.10,0.24 --tipo claro --texto "Wives try this for the" --texto2 "hardest woodies"
>     python .../encaja_fuente.py STILLS/refs_rotulos/T06_50.png --banda 0.72,0.85 --tipo oscuro         --texto "lo que dice el subtitulo" [--texto2 "segunda linea"] [--escalado-a 1080]
> Salida: ranking de fuentes con el tamaño que encaja y su error. 0 $. No escribe ningún fichero.
> …

Paquetes de terceros: PIL · Variables de entorno: ninguna · 148 líneas

### `fotogramas_estables.py`

> REFERENCIA - ELIGE EL FOTOGRAMA ESTABLE de cada plano (nunca el de la transicion).
> 
> Para cada corte del original mide varios candidatos repartidos por el plano y se queda con el frame
> asentado: el que tiene la cara mejor detectada y mas grande, desempatando por nitidez (un barrido de
> corte baja la cara y sube los bordes). Sirve para sacar la base sobre la que se limpia un plano o se
> hace un swap, sin caer en el fotograma del fundido.
> 
> Uso (desde la carpeta del proyecto):
>     python <repo>/herramientas/referencia/fotogramas_estables.py --video REF/V28_Reference.mp4 --cortes cortes_premiere.json
>     python .../fotogramas_estables.py [--solo 5 13] [--fracs 0.18 0.30 0.45 0.60 0.75]
>                                       [--out STILLS/base_raw] [--candidatos STILLS/candidatos]
>                                       [--json _mesa_local/frames_elegidos.json] [--tira _mesa_local/tira_frames_elegidos.jpg]
>                                       [--por-hoja 4]
> 
> Dos posturas:
>   SIN flag            elige el mejor fotograma del plano (el del centro, el mas asentado). Vale para
> …

Paquetes de terceros: PIL, cv2, numpy, uso_log · Variables de entorno: ninguna · 216 líneas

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

### `medir_caja.py`

> Mide la GEOMETRÍA EXACTA de una caja de rótulo quemada en un fotograma (caja clara con texto oscuro, o caja de color con texto claro).
> 
> Para qué sirve: `referencia/medir_rotulos_original.py` dice DÓNDE están los rótulos del original y su alto aproximado.
> Este va a un fotograma concreto y saca el rectángulo exacto de cada caja (bordes, radio de esquina, relleno interior
> entre el borde de la caja y las letras, alto de línea, alto de mayúscula, color de caja y de texto). Con esos números se
> ajustan `video/subs_cajas_mov.py` y las tarjetas (`--alto-caja`, `--radio`, `--relleno`, `--tam`, `--cy`).
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>/herramientas/referencia/medir_caja.py STILLS/refs_rotulos/T03_10.png
>     python .../medir_caja.py STILLS/refs_rotulos/T04_10.png --banda 0.50,0.75     # solo la franja donde está la caja
>     python .../medir_caja.py STILLS/refs_rotulos/T01_30.png --tipo oscuro          # caja de COLOR con texto CLARO (la roja)
> Salida: por caja: bbox, w x h, radio, rellenos, líneas de texto detectadas y colores. Coste: 0 $.
> Nota: trabaja sobre los píxeles del propio fotograma. Para pasarlos a 1080x1920 multiplique por 1080/ancho.

Paquetes de terceros: PIL · Variables de entorno: ninguna · 142 líneas

### `medir_rotulos_original.py`

> Mide los ROTULOS QUEMAOS de un vídeo de referencia: cajas de subtitulo y tarjetas de color (caja roja de headline).
> 
> Para qué sirve: antes de hacer los subtítulos y los gráficos overlay de un redoblaje hay que MEDIR el original
> (qué caja usa, de qué color, qué alto, a qué altura del cuadro, con qué color de texto). Con esos números se ajustan
> `video/subs_cajas_mov.py`, `video/subs_texto_mov.py` y `video/rotulo_oferta_mov.py`. Si el original es otro, se vuelve
> a medir: los defaults de esos scripts son de otros anuncios.
> 
> Lee los rótulos sobre fotogramas sacados al 10/30/50/70/90 % de cada corte de `mapa_guion_cortes.json` (o del vídeo
> entero si no hay mapa). Detecta bandas de píxeles casi-blancos (cajas claras) y de píxeles rojos saturados (tarjetas
> de headline), y reporta su geometría en píxeles del propio vídeo, el centro como % de la altura (es lo que piden los
> scripts: `--cy`) y el color dominante del texto dentro de la caja.
> 
> Uso (desde trabajo/videos/<Vxx>/):
>     python <repo>/herramientas/referencia/medir_rotulos_original.py --video CLIPS/orig/T01.mp4 --mapa mapa_guion_cortes.json
>     python .../medir_rotulos_original.py --video REF/V28_Reference.mp4 --cortes "0-4.8,4.8-9.77"   # sin mapa
>     python .../medir_rotulos_original.py --video CLIPS/orig/T01.mp4 --porc 0.5 --salida-stills STILLS/refs_rotulos
> …

Paquetes de terceros: PIL · Variables de entorno: ninguna · 119 líneas

### `verifica_fotogramas.py`

> Referencia - comprueba los fotogramas que ya elegiste como base de cada toma: que cada fichero sea de verdad
> el tiempo que dice su `.json`, que este DENTRO de su corte, y que dos tomas distintas no esten usando el mismo
> plano. Es el control que cierra la discusion "esto esta duplicado": se mide, no se opina.
> 
> Uso (desde el proyecto, con STILLS/inicios/T01.jpg... y _mesa_local/frames_11.json de fotogramas_estables.py):
>     python <repo>\herramientas\referencia\verifica_fotogramas.py --video REF/V28_Reference.mp4         --cortes cortes_premiere.json --frames STILLS/inicios --json _mesa_local/frames_11.json --prefijo T
> Sale por consola una tabla (toma | tiempo anotado | tiempo real del fichero | si cae dentro de su toma) y la
> lista de parejas de tomas que se parecen. Escribe `_mesa_local/verificacion_frames.json` y una tira de tres
> columnas por toma: el fichero | el video en el tiempo anotado | el video en el tiempo real. Requiere opencv + Pillow.

Paquetes de terceros: PIL, cv2, numpy, uso_log · Variables de entorno: ninguna · 145 líneas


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


## herramientas/sistema

### `leer_docx.py`

> Leer el TEXTO de un .docx (sin python-docx y sin red): briefs, guiones y comparativas que llegan de Drive.
> 
> uso:  python leer_docx.py "ruta/Guion - V28.docx" [max caracteres]   (por defecto 6000)
> Salida: el texto del documento, con los parrafos separados y las entidades (&amp;, &#8217;, &#8211;) resueltas.
> Solo stdlib (zipfile + re). Sirve cuando python-docx no esta instalado en la PC: los .docx de 00_BRIEF se leen igual.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 33 líneas


## herramientas/video

### `acting_tomas.py`

> Gemini (ve el video con audio) describe el ACTING del original en cada toma del plan.
> Uso (desde la carpeta del proyecto): python ../../../../herramientas/video/acting_tomas.py [T01 T02 ...]
> Entradas: TAKES/vo/plan_tomas.json (k, ini, fin), REF/<Vxx>_Reference.mp4 (el unico *_Reference.mp4 de REF/). Salida: QC/acting_<k>.md.
> Clave GEMINI_API_KEY del .env del repo (no se imprime).

Paquetes de terceros: requests · Variables de entorno: ninguna · 25 líneas

### `bucle_edicion_nb.py`

> Bucle de edicion de UN fotograma con Nano Banana 2.1 (sin pegar ni componer: se edita el fotograma completo).
> Gemini escribe el prompt de edicion, NB 2.1 genera, Gemini critica original vs nuevo y se itera. Generaliza el de V739.
> Modos:
>   bolsa : sustituye la bolsa rival por la de Selvia; guia magenta con la huella de la bolsa original; mide el tamano (tol. 20 %).
>   libre : cualquier otro cambio (ingredientes, capsula, tarjeta); sin guia de tamano.
> Uso (raiz del repo; el fotograma va en EDITS/<proyecto>/_omni/frames/<clave>.png):
>   python herramientas/video/bucle_edicion_nb.py C21 --proyecto V741 --modo bolsa --extra "..." [--refs a.png b.png] [--rondas 3] [--sin-pegatina-texto]
> Salida: EDITS/<proyecto>/_omni/bucle/<clave>_r#.png, _r#_critica.json, <clave>_final.png. Imprime tokens de Gemini (texto); cada imagen NB cuesta aparte.
> Clave GEMINI_API_KEY de .env (nunca se imprime).

Paquetes de terceros: PIL, requests · Variables de entorno: ninguna · 73 líneas

### `calco_objeto.py`

> Calco de un objeto sobre un plano de vídeo: sustituye un objeto (p. ej. el paquete viejo) por una versión editada UNA sola vez,
> siguiendo su movimiento fotograma a fotograma. Todo lo demás del original (cámara, manos, fondo, fundidos) queda intacto.
> 
> Por qué: generar/editar cada fotograma por separado (Nano Banana, Omni) parpadea (tamaño y texto cambian de uno a otro).
> Aquí el objeto nuevo sale de UNA imagen aprobada y se pega con la homografía del objeto original, con las manos del original delante.
> 
> Uso (desde la raíz del repo):
>   python herramientas/video/calco_objeto.py CARPETA_FRAMES FOTO_CLAVE_IDX CLAVE_EDITADA.png "x1,y1;x2,y2;x3,y3;x4,y4" SALIDA_DIR [--dilatar 6]
>   CARPETA_FRAMES: f0000.png ... (originales, todos del mismo plano); FOTO_CLAVE_IDX: índice del fotograma clave;
>   CLAVE_EDITADA: el fotograma clave con el objeto nuevo (cualquier resolución: se alinea con el original por SIFT);
>   el polígono son las esquinas del objeto VIEJO en el fotograma clave (sentido horario).
> Salida: SALIDA_DIR/c0000.png ... y SALIDA_DIR/mask_*.png (máscara usada) para revisar.

Paquetes de terceros: cv2, numpy · Variables de entorno: ninguna · 101 líneas

### `clavar_bordes.py`

> Clava el primer y el ultimo fotograma de un clip generado (Omni inicio->fin) a dos imagenes EXACTAS.
> 
> Omni respeta inicio y fin "casi" (deriva de 2-8 sobre 255 en V812): en el corte con el plano de al lado se nota. Esto deja el
> fotograma 0 y el ultimo identicos a las imagenes dadas y mezcla N fotogramas hacia el contenido generado, asi no hay salto.
> Salida: 1080x1920, 25 fps, SIN audio (-an), H.264 crf 14.
> 
> Uso (desde la raiz del repo):
>   python herramientas/video/clavar_bordes.py clip.mp4 ini.png fin.png salida.mp4 [--mezcla 6] [--fps 25] [--size 1080x1920]
>   ini/fin pueden ser un fotograma de un video: "base.mp4@2092" (indice de fotograma, empieza en 0).
> Imprime el error medio (0-255) de los bordes contra las imagenes: debe salir ~0-1 (compresion).

Paquetes de terceros: PIL, numpy · Variables de entorno: ninguna · 50 líneas

### `extraer_frames_cortes.py`

> Extrae fotogramas (inicio, medio, fin) de cada corte de un video y monta hojas de contacto numeradas.
> 
> Uso (rutas absolutas, no toca trabajo/):
>   python herramientas/video/extraer_frames_cortes.py <video> <cortes.json> <carpeta_salida> [--por-hoja 8] [--ancho 360]
> 
> cortes.json = lista de {"corte": 1, "ini": 0.0, "fin": 1.56}  (segundos de la secuencia de Premiere).
> Salida: <salida>/C##_ini.png, C##_med.png, C##_fin.png y <salida>/hojas/hoja_##.jpg (frame medio de cada corte, con su C## y tiempos).

Paquetes de terceros: PIL · Variables de entorno: ninguna · 42 líneas

### `hoja_imagenes.py`

> Hoja de contacto de imágenes sueltas, con rótulo: para mirar de una vez los frames de una tanda.
> 
> Sirve para lo que hay que mirar antes de generar o de gastar: los 11 fotogramas aprobados de un vídeo,
> las variantes de un swap, los packs generados. No mide nada: es la hoja para abrir y comprobar que lo
> que va a entrar en el motor es lo que se aprobó (ropa, encuadre, cuántas personas, qué hay en cuadro).
> 
> Uso:
>     # una tanda entera, por patrón (con {t}):
>     python <repo>/herramientas/video/hoja_imagenes.py --patron "TOMAS/PRODUCTO/{t}_producto_v1.png"         --tomas T01 T02 T03 --columnas 4 --ancho 300 --salida STILLS/hoja_frames.jpg
> 
>     # o una lista de ficheros:
>     python <repo>/herramientas/video/hoja_imagenes.py --imagenes CAST/esposa_front.png CAST/marido_front.png
> 
> Rótulo de cada cuadro: --etiquetas "a|b|c" (una por imagen) o, con --patron, el id de la toma.

Paquetes de terceros: PIL · Variables de entorno: ninguna · 84 líneas

### `igualar_color_clip.py`

> Iguala el color de un clip al ultimo fotograma del clip anterior (corte invisible), sin pasar por Premiere.
> 
> Ajusta un polinomio de grado 3 en LAB entre el primer fotograma del clip y el fotograma de referencia (el clip se genero
> a partir de ese fotograma, asi que es la misma escena y pose) y lo aplica a TODOS los fotogramas. El audio se copia.
> Imprime la diferencia por zonas (pared alta/baja, puerta, toalla, global) antes y despues.
> 
> Uso:
>   python herramientas/video/igualar_color_clip.py --ref anterior.mp4 --ref-t 5.43 --clip nuevo.mp4 --out nuevo_C.mp4 [--clip-t 0] [--ref-img frame.png]
>   (--ref-img sustituye a --ref/--ref-t cuando la referencia ya es un PNG; --clip-t = instante del clip que corresponde a la referencia)
> Ejemplo V735: T02 contra T01 crudo, luego el bloque 1 contra el T02 igualado, etc. (la cadena nunca toca el T01).

Paquetes de terceros: cv2, numpy · Variables de entorno: ninguna · 88 líneas

### `montar_base_habla.py`

> Monta la base de un talking head hecho con clips de Flow/Omni (uno por tramo del guion).
> 
> Uso (raiz del repo creative; clave ELEVENLABS_API_KEY en .env):
>   python herramientas/video/montar_base_habla.py <carpeta_clips> <salida.mp4> clipA.mp4 clipB.mp4 ...
> Por cada clip: STT para saber donde empieza y acaba la voz, recorta cabeza y cola de aire
> (0,12 s antes de la primera palabra, 0,20 s tras la ultima), iguala el volumen (loudnorm) y
> concatena sin tocar el audio. Guarda <salida>.cortes.json (inicio de cada clip en el montaje) y
> mide el salto de imagen en cada union (diferencia media 0-255 entre ultimo y primer fotograma).
> Salida 720x1280 a 24 fps (la de Omni): es un borrador de comprobacion, no el final.

Paquetes de terceros: PIL · Variables de entorno: ninguna · 60 líneas

### `paquete_parche_clip.py`

> Sustituye el paquete de un clip de camara FIJA por el paquete corregido, fotograma a fotograma, sin volver a generar el clip.
> 
> Cuando el clip ya esta aprobado y solo falla el paquete (texto viejo, falta la franja superior o la insignia 18 EN 1), se compone
> el packshot real sobre UN fotograma (herramientas/imagen/componer_paquete.py) y este script pega ese resultado en todos los
> fotogramas. Donde algo pasa por encima del paquete (burbujas, rotulos, dedos) el fotograma se respeta.
> 
> Uso:
>     python <repo>\herramientas\video\paquete_parche_clip.py --entrada clip.mp4 --ref-vieja f3.png --ref-nueva f3_new.png \
>         --salida clip_v2.mp4 [--silueta sil.png] [--umbral 34] [--margen 3] [--crf 14] [--debug DIR]
> 
> --ref-vieja : el fotograma del clip (PNG a la resolucion del clip) usado como base en componer_paquete.py.
> --ref-nueva : ese mismo fotograma con el paquete corregido.
> --umbral    : diferencia (0-255) respecto a --ref-vieja a partir de la cual se considera que algo tapa el paquete y se conserva el original.
> La salida lleva el mismo codec y formato que el original (sin etiquetas de color, igual que los clips de V727).
> No sobrescribe: si --salida existe, aborta (regla: cada version con nombre nuevo).

Paquetes de terceros: cv2, numpy · Variables de entorno: ninguna · 155 líneas

### `placa_final_alfa.py`

> Placa final de anuncio (titulo de marca + cajas con check + CTA neon con flechas) en .mov ProRes 4444 CON ALFA.
> Clon de la placa de cierre de un anuncio de referencia (V569): mismas posiciones, ritmo y animaciones, con el copy de Selvia.
> 
> Uso (desde la raiz del repo):
>   python herramientas/video/placa_final_alfa.py <salida.mov> [--copy copy.json] [--dur 14.03] [--fps 25] [--ancho 1080 --alto 1920]
> Sin --copy usa el copy de Selvia de V569. El JSON puede traer: titulo, cajas (3 listas de 2 lineas), cta (2 lineas).
> Tiempos (segundos desde el inicio de la placa; los de V569: placa empieza en 340,5 s del original):
>   titulo 0-... | caja1 3,75 | caja2 5,0 | caja3 5,6 | CTA 6,7 | flechas 7,2 | titulo y cajas salen a 11,9 | CTA+flechas hasta el final.
> Fuentes: Montserrat ExtraBold (titulo y CTA) y Poppins Regular (cajas), de C:\Windows\Fonts.
> La referencia mide 720x1274; las coordenadas estan en ese espacio y se escalan al lienzo de salida.

Paquetes de terceros: PIL, numpy, salida_segura · Variables de entorno: ninguna · 220 líneas

### `qc_clips_stt.py`

> QC de clips de habla (Flow/Omni) contra el guion con ElevenLabs STT.
> 
> Uso (desde la raiz del repo creative, clave ELEVENLABS_API_KEY en .env):
>   python herramientas/video/qc_clips_stt.py <PROMPTS_FLOW.txt> <carpeta_clips> <prefijo> 4 5 6 7
> Lee de cada bloque '==== CLIP NN' las frases entre comillas (She says, in Spanish: "...") y
> busca <carpeta_clips>/<prefijo>_C<NN>_v1.mp4 (opcion --v 2 para otra version). Imprime texto
> oido, palabras que faltan/sobran, inicio y fin de voz y reposo final. Los numeros los normaliza
> el STT ("3:00 a.m."): se escuchan a mano.

Paquetes de terceros: ninguno · Variables de entorno: QC_VER · 45 líneas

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

### `rotulo_antes_despues_mov.py`

> Rotulo «antes -> despues» del hook de V791 (clon del original ROVINA R1): caja roja a la izquierda,
> flecha blanca y caja verde a la derecha, texto blanco condensado en 2 lineas, sobre la mesa.
> Medido sobre V791_Reference (720x1280): caja roja x142-332 y1074-1148 (196,30,41); verde x404-581 (39,156,75); flecha x345-395.
> Salida: .mov ProRes 4444 con alfa, estatico durante --dur segundos (como el original).
> 
>   python herramientas/video/rotulo_antes_despues_mov.py --izq "AGRANDADA|INFLAMADA" --der "REDUCIDA|NORMAL" --dur 6 --ancho 1080 --alto 1920 --salida V791_rotulo_hook.mov
>   --png solo escribe el PNG de prueba. Coste: CPU, 0 $.

Paquetes de terceros: PIL · Variables de entorno: ninguna · 37 líneas

### `rotulo_oferta_mov.py`

> Rotulo de oferta de dos lineas con el estilo del original de V775 (medido en REF/V775_Reference.mp4, seg. 167,3-170,4, y pasado a 1080x1920):
> amarillo (238,247,16), Montserrat ExtraBold en mayusculas, sombra negra suave, sin caja, arriba sobre el techo (linea 1 al 16 % de la altura, linea 2 al 21 %).
> Animacion copiada del original: la linea 1 entra en ~0,35 s subiendo y ampliandose (escala 0,7->1, 55 px, opacidad 0->1) y se queda fija; la linea 2 se funde en 0,5 s
> y va creciendo mientras se mantiene (escala 1-0,49*(1-p)^2 con p = tiempo/2 s, tope 1). Ambas desaparecen en seco en --fin (el corte del plano).
> Salida: .mov ProRes 4444 con alfa de toda la secuencia (--dur), para soltarlo en el segundo 0 sobre la pista de arriba, como los subtitulos.
> uso: python herramientas/video/rotulo_oferta_mov.py --linea1 "COMPRA 2" --linea2 "LLEVATE 1 GRATIS" --t1 158.47 --t2 159.87 --fin 161.875 --dur 181.5833 --fps 24 --salida <x.mov>
> (--png t x.png saca el fotograma de ese instante para comparar). Si otro original usa otro estilo, hay que medirlo de nuevo. Coste: solo CPU, 0 $.

Paquetes de terceros: PIL, salida_segura · Variables de entorno: ninguna · 87 líneas

### `rotulos_ref_mov.py`

> Renderiza los ROTULOS de un clon (subtítulos en caja y tarjetas de color) en un .mov ProRes 4444 con ALFA, con el estilo MEDIDO en su original.
> 
> Para qué sirve: cuando el vídeo se ha generado de cero (tomas limpias, sin rótulos quemados), los subtítulos y los
> gráficos se ponen encima como una capa transparente: se sueltan en el segundo 0 sobre una pista de arriba y no tocan el
> montaje. El estilo NO se inventa: se mide en el original con `referencia/medir_rotulos_original.py` y
> `referencia/medir_caja.py`, y esos números se pasan aquí. En otro anuncio hay que volver a medirlos.
> 
> Qué hace cada item del plan:
>   sub      caja de subtítulo: UN rectángulo redondeado por subtítulo, que abraza sus 1-2 líneas de texto (como el
>            original), centrada en --cx y a la altura --cy del propio item (el original baja y sube según dónde esté el
>            producto o la cara). Texto con puntuación y en el tamaño del guion.
>   tarjeta  tarjeta de headline (la roja de apertura): rectángulo de color con texto claro, tamaño y posición fijos.
> Ambos aparecen y desaparecen EN SECO en su ini/fin (sin fundido), como el original. Los cambios de cue nunca caen en
> un hueco: los corta `premiere/cortar_por_cortes.py` contra los cortes de la secuencia.
> 
> Uso (desde trabajo/videos/<Vxx>/):
> …

Paquetes de terceros: PIL, salida_segura · Variables de entorno: ninguna · 155 líneas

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
> Sube cada ref a Magnific (URL temporal), lanza la tarea, espera y baja el mp4 a `out` (si ya existe, lo salta: no se paga dos veces). Sin musica; sin efectos de sonido salvo que el job lleve "sound_effects": true (con true Seedance genera la VOZ del dialogo: sin eso el mp4 sale MUDO).
> La clave MAGNIFIC_API_KEY se lee del entorno o de la variable de usuario de Windows; nunca se imprime. Coste estimado ~0,55 $/s a 720p (la API no lo devuelve).

Paquetes de terceros: ninguno · Variables de entorno: MAGNIFIC_API_KEY · 80 líneas

### `seedance_magnific.py`

> Genera UN clip con Seedance 2.5 Pro por Magnific (reference-to-video) sin node: version Python de .claude/skills/ia-drama/scripts/seedance.mjs.
> uso (desde la raiz del repo): python herramientas/video/seedance_magnific.py --prompt-archivo p.txt --refs a.jpg,b.jpg,c.jpg --duracion 15 --res 720p --out ruta/clip.mp4
> Las refs se suben a Magnific (URL publica) y se citan en el prompt como @Image1..@ImageN en el orden dado. No musica, con efectos de sonido, 9:16.
> Clave MAGNIFIC_API_KEY: entorno / variable de usuario de Windows / .env; nunca se imprime. Coste estimado (la API no lo devuelve): 720p ~0,55 USD/s, 1080p ~0,97 USD/s.

Paquetes de terceros: ninguno · Variables de entorno: MAGNIFIC_API_KEY · 60 líneas

### `subs_cajas_mov.py`

> Subtitulos en CAJA (una caja redondeada por linea, texto en minusculas) en un .mov con TRANSPARENCIA (ProRes 4444 con alfa), para soltar sobre Premiere.
> Estilo medido sobre la referencia de V720 (720x1280, reescalado a 1080x1920): caja blanca con texto negro; las primeras N cues (el hook) en caja roja oscura con texto blanco.
> Medidas en 1080x1920: caja de una linea 75 px de alto, radio 12, relleno lateral 13, letra Proxima Nova Bold 56, centro del bloque al 58,7 % de la altura (y=1127),
> ancho maximo de caja 980; si no cabe en una linea se parte en dos (reparto voraz) y las cajas de las dos lineas se tocan.
> 
> Los TIEMPOS y el TEXTO de cada cue salen de un *_cues.txt de subs_karaoke_mov.py (ya cortado por sentido, con los cambios clavados en los cortes de Premiere):
>   python herramientas/video/subs_karaoke_mov.py --guion g.txt --stt s.json --grupos grupos.txt --manda-guion --cortes cortes.json --fps 25 --dur 106 --salida tmp/x.mov
>   python herramientas/video/subs_cajas_mov.py --cues tmp/x_cues.txt --salida <carpeta>/V720_ES_subs_cajas.mov --dur 106 --rojas 2
> Cambio de cue = salto limpio (sin animacion), como la referencia. Coste: solo CPU, 0 $.

Paquetes de terceros: PIL, salida_segura · Variables de entorno: ninguna · 129 líneas

### `subs_cajas_original_mov.py`

> Subtítulos en CAJA con el estilo MEDIDO en el original, en un .mov ProRes 4444 con alfa de toda la secuencia.
> 
> Para qué sirve: cuando el vídeo se ha generado de cero (tomas limpias, sin rótulos quemados que tapar), los subtítulos se
> ponen como capa transparente encima del montaje: se suelta en el segundo 0 sobre una pista de arriba y no se toca la
> secuencia. El estilo no se inventa: se mide en la referencia con `referencia/medir_rotulos_original.py` (dónde están las
> cajas y su `cy`) y `referencia/medir_caja.py` (caja, rellenos, radio, paso) y esos números se pasan aquí. **Si el
> original es otro, se vuelve a medir**: los defaults de este fichero son los medidos en V28 (UltimaPeak).
> 
> Estilo por defecto (18 dic, sobre V28_Reference.mp4 720x1280 pasado a 1080x1920 x1,5): Arial Bold 60 —calibrado:
> reproduce el ancho de línea del original dentro de 2,5 px—, texto negro, caja blanca radio 10, relleno lateral 22,
> vertical 20, paso 88,5. **UNA caja por LÍNEA**, ajustada a su propio ancho y pegada a la otra: así las hace el original.
> Cada cue va a la `cy` de su corte (el original sube y baja la caja según dónde estén la cara y el producto).
> 
> Ajusta (no opcional): los tiempos salen de `premiere/cuerpos_desde_transcripcion.py`. Aquí se comprueba: ningún bloque
> pasa de `--maxw-caja` y ninguno se sale del cuadro.
> 
> …

Paquetes de terceros: PIL, salida_segura · Variables de entorno: ninguna · 148 líneas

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

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 369 líneas

### `subs_original_caja_gris_mov.py`

> Subtitulos con el estilo del ORIGINAL de V786 (medido sobre REF/V786_Reference.mp4, 720x1280): texto blanco Bold sobre una caja gris oscura
> translucida por linea (las cajas de dos lineas se tocan), una caja por linea con el ancho de su texto, centradas; centro del bloque al 77 % de la altura
> (y 987 sobre 1280). Medidas en 720x1280: caja de una linea 62 px de alto (y 925-987 la primera), relleno lateral 27, radio 10, letra Open Sans Bold 39 (el original lleva una
> Inter parecida; con esta el texto de "chorrito debil goteadas" mide 455 px frente a los 460 del original). Todo se escala si --ancho/--alto no son 720x1280.
> Entrada: un *_cues.txt de subs_karaoke_mov.py ('h:mm:ss.cc -> h:mm:ss.cc  texto'). Salida: .mov ProRes 4444 con alfa para soltar sobre la secuencia.
>   python herramientas/video/subs_original_caja_gris_mov.py --cues x_cues.txt --salida <x>.mov --dur 180.27 --fps 30 --ancho 1080 --alto 1920
> Cambio de cue = salto limpio. Coste: solo CPU, 0 $. Si otro original usa otro estilo, hay que medirlo de nuevo (ver subs_cajas_mov.py para cajas blancas).

Paquetes de terceros: PIL, salida_segura · Variables de entorno: ninguna · 134 líneas

### `subs_original_mov.py`

> Subtitulos con el estilo EXACTO del original de V735 (medido sobre REF/V735_Reference.mp4, 720x1280) en un .mov ProRes 4444 con transparencia.
> Dos estilos, como el original:
>   - HOOK (primer cue): caja blanca redondeada (x 36-683, y 618-773 sobre 720x1280), texto negro Montserrat Medium 41, 3 lineas centradas, paso de linea 44, con emoji.
>   - CUERPO: texto blanco con contorno negro fino (2 px), Montserrat Medium 40, 2 lineas centradas, paso de linea 42, centro del bloque al 70 % de la altura (y 895 sobre 1280).
> Todo se escala si --ancho/--alto no son 720x1280. Cambio de cue = salto limpio.
> Entrada: un *_cues.txt de subs_karaoke_mov.py ('h:mm:ss.cc -> h:mm:ss.cc  texto'); --agrupar junta los cues de 1-4 palabras en cues de 2 lineas (5-8 palabras, cortes por sentido).
>   python herramientas/video/subs_original_mov.py --cues x_cues.txt --agrupar --hook-hasta 3.83 --hook-texto "..." --salida V735_ES_subs_original.mov --dur 114.708 --fps 24
> Coste: solo CPU, 0 $.

Paquetes de terceros: PIL, salida_segura · Variables de entorno: ninguna · 220 líneas

### `subs_palabra_mov.py`

> Subtitulos de UNA PALABRA en amarillo, copia del estilo del original de V810 (Resilia R129), en un .mov ProRes 4444 con transparencia para soltar sobre Premiere.
> Medido sobre V810_Reference.mp4 (720x1280, 30 fps) y escalado a 1080x1920 (x1,5):
>   - una sola palabra a la vez, MAYUSCULAS, sin signos (solo el apostrofe), centrada: relleno amarillo E2FC02 (R226 G252 B2), contorno negro ~9 px, sombra suave debajo.
>   - altura de mayuscula 55,5 px (37 px en 720), linea de base en y=979,5 (653 en 720), centro del texto al 49,6 % de la altura.
>   - fuente: la que mejor casa con el original por forma y proporcion es Inter Tight Black (REALIZE 5,63 y DON'T 4,25 de ancho/alto frente a 5,5 y 4,2 medidos).
>   - animacion pop-in en cada palabra: escala 1,40 -> 0,87 -> 1,03 -> 1,0 en los 4 primeros fotogramas (al ritmo del original) y se queda.
>   - la palabra se mantiene hasta que empieza la siguiente; si hay una pausa larga se quita 0,15 s despues de acabar.
> Texto = el guion (manda el guion); TIEMPOS = los de la transcripcion de Premiere ya convertidos a tiempo de secuencia (json con words[start,end]).
> Uso (raiz del repo): python herramientas/video/subs_palabra_mov.py --guion guion_texto.txt --stt stt_seq.json --dur 95.56 --fps 25 --salida <carpeta>/V810_ES_subs_original.mov
> Coste: solo CPU, 0 $.

Paquetes de terceros: PIL, numpy · Variables de entorno: ninguna · 92 líneas

### `subs_pildora_mov.py`

> Subtitulos en PILDORA con el estilo del original de V775 (medido sobre su referencia y sobre un fotograma 1080x1920): texto blanco Montserrat Bold 60,
> minusculas y SIN signos de puntuacion (asi son los del original), sobre una pildora negra al 50 % de transparencia, esquinas redondeadas, una sola linea,
> centrada al 71 % de la altura. Medidas en 1080x1920: pildora 97 de alto, relleno lateral 14,6, radio 14, linea de base a 70 px del borde superior de la pildora,
> centro de la pildora en y=1365,5. Si una cue no cabe en --maxw se parte en dos lineas (las pildoras se tocan).
> Los cues salen de un *_cues.txt ('h:mm:ss.cc -> h:mm:ss.cc  texto', dos espacios) y el .mov es ProRes 4444 con alfa para soltar sobre Premiere.
>   python herramientas/video/subs_pildora_mov.py --cues x_cues.txt --salida <carpeta>/V775_ES_subs.mov --dur 181.583 --fps 24 [--nombres Selvia]
>   --png x.png --texto "you're up at 3:00am"   (una cue suelta, para comparar con un fotograma)
> Si otro original usa otro estilo, hay que medirlo de nuevo. Cambio de cue = salto limpio. Coste: solo CPU, 0 $.

Paquetes de terceros: PIL, salida_segura · Variables de entorno: ninguna · 130 líneas

### `subs_texto_mov.py`

> Subtitulos de texto blanco con contorno negro (sin caja) en un .mov ProRes 4444 con alfa, desde un .srt. Todo parametrizado para copiar el estilo
> medido de un original (V812: Poppins Medium 41, contorno 3, centro al 67,6 % de la altura, paso 42,5, ancho max 460, sobre 720x1280; todo se escala por ancho/720).
> Cambio de cue = salto limpio. Una linea; si no cabe en --maxw pasa a dos (primera linea lo mas llena posible).
> Uso (raiz del repo):
>   python herramientas/video/subs_texto_mov.py --srt x.srt --salida x.mov --dur 125.72 --fps 25 --ancho 1080 --alto 1920 [--fuente Poppins-Medium.ttf --tam 41 --contorno 3 --cy 0.6758 --paso 42.5 --maxw 560]
>   --png prueba.png --texto-prueba "frase"  -> solo un PNG de prueba.
> Coste: 0 $ (CPU).

Paquetes de terceros: PIL, salida_segura · Variables de entorno: ninguna · 72 líneas

### `tira_toma.py`

> Tira de revisión de una TOMA generada: el fotograma base | la toma en los segundos del acting.
> 
> Sirve para mirar, de un vistazo y en una sola imagen: el fotograma aprobado (la imagen 1 que se
> pasó al motor) | la toma generada en los momentos que mandan los tiempos del acting (habla, entra,
> transferencia, trago...). Es lo que hay que abrir antes de decir «esta toma funciona» o de reintentar.
> 
> Uso (desde la carpeta del proyecto, p. ej. trabajo/videos/cayenne/V28/):
>     python ../../../../herramientas/video/tira_toma.py TAKES/T01_v1.mp4         --base TOMAS/APROBADAS/S_T01.png --segundos 0.1,1.2,2.0,2.6,3.0,3.4,3.9,4.4,4.8         --etiquetas "habla|baja|remueve|entra|handoff|mastica|traga|bebe" --alto 400
> 
> - `--base` es opcional: sin él, solo la toma.
> - `--dos <mp4>` añade los mismos segundos de otro vídeo (la referencia, u otra versión de la toma).
> - `--etiquetas` con `|` entre etiquetas, una por segundo; sin ella salen los segundos.
> - Salida: STILLS/tiras/<toma>_tira.jpg (o la que se pase con `--salida`). Imprime la ruta.

Paquetes de terceros: PIL · Variables de entorno: ninguna · 89 líneas

### `verificar_subs_cortes.py`

> Verifica un .mov de subtitulos (ProRes 4444 con alfa) contra los cortes de la secuencia: saca del CANAL ALFA del propio mov los fotogramas en que cambia el texto (entra, sale o pasa a otro cue)
> y mide la distancia de cada cambio al corte mas cercano. No mira el texto: mira lo que de verdad se ve en el render.
> 
> Uso (desde la raiz del repo):
>   python herramientas/video/verificar_subs_cortes.py <subs.mov> <cortes.json> [--fps 25] [--ventana 8]
> cortes.json = lista de segundos de los cortes (los inicios de clip de la pista de video de la secuencia de Premiere).
> Salida: cuantos cambios caen EXACTO en un corte, cuantos a 1-2/3-6 fotogramas, y la lista de los que quedan cerca pero no en el corte (para revisar).

Paquetes de terceros: numpy · Variables de entorno: ninguna · 50 líneas

### `vo_tiempos_tomas.py`

> Mide la cadencia del habla de cada toma (ElevenLabs Text to Dialogue) y calcula la duracion del clip Omni.
> Uso (desde la raiz del repo): python herramientas/video/vo_tiempos_tomas.py <carpeta_proyecto> <voice_id> [factor] [claves T##...]
> Entrada: <carpeta_proyecto>/TAKES/vo/plan_tomas.json = [{"k":"T01","ini":0.0,"fin":6.17,"texto":"..."}, ...]
> Salida: <carpeta_proyecto>/TAKES/vo/tiempos_tomas.tsv y mp3 por toma (solo para MEDIR; no van al video).
> Duracion = ceil(factor x habla + 0,3), 3-10 s (protocolo V735: factor 0,75). Calibrar el factor con el STT de los clips reales.
> La clave se lee del .env del repo; nunca se imprime.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 29 líneas


## herramientas/voz

### `ajustar_vo_a_referencia.py`

> Ajusta un VO de ElevenLabs Text to Dialogue (con tiempos) al ritmo de una referencia, frase a frase, SIN cambiar de tono:
> recorta cada frase (sin la etiqueta de acting ni la pausa), la acelera con rubberband (pitch intacto) solo lo necesario y la recoloca
> con los huecos de la referencia. Entrega el VO ajustado, el natural recortado (sin intro) y una tabla de tiempos.
> Uso (raiz del repo creative):
>   python herramientas/voz/ajustar_vo_a_referencia.py <X.tiempos.json> <X.mp3> <referencia_frases.json> <salida_dir> <prefijo> [--k=1.15] [--max=1.22] [--hueco-min=0.22]
> referencia_frases.json = [{"t0": seg, "t1": seg}, ...] una por frase (la del audio original). La 1a entrada del dialogo es la linea de prueba y se descarta.
> --k: cuanto mas largo se permite el espanol que el original (1.15 = 15 %). --max: tope de aceleracion por frase (>1.25 suena a prisa artificial).
> Escribe <prefijo>_ajustado.wav/.mp3, <prefijo>_natural.mp3 (todas las frases pegadas sin intro, sin tocar) y <prefijo>_tiempos.json.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 52 líneas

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

### `muestra_voz.py`

> Junta trozos de voz de varias tomas en UN wav de muestra (para clonar una voz con clonar_voz_y_vo.py).
> 
> Uso (desde la raiz del repo; rutas relativas al lugar desde donde se lance):
>   python herramientas/voz/muestra_voz.py <salida.wav> <clip.mp4>:<ini>-<fin> [<clip.mp4>:<ini>-<fin> ...]
>   p. ej.  python herramientas/voz/muestra_voz.py trabajo/videos/V569/VOICE/patricia_ref.wav trabajo/videos/V569/TAKES/T08_v1.mp4:1.7-4.3
> Los tiempos salen de las transcripciones por palabra de la mesa (<proyecto>/_mesa_local/stt/V_T##_v#.json: 's' y 'e' de cada palabra).
> Cada trozo se corta con 0,1 s de margen, se pasa a mono 44,1 kHz y se unen con 0,25 s de silencio. No toca nada de las tomas.

Paquetes de terceros: ninguno · Variables de entorno: ninguna · 36 líneas

### `swap_voz_por_hablante.py`

> Cambia la VOZ de cada hablante de una toma (Voice Changer de ElevenLabs, speech-to-speech), tramo a tramo.
> Sirve para tomas de Seedance hechas a mano donde la voz no coincide con la del personaje, tambien cuando hablan DOS personajes en la misma toma.
> 
> Uso (desde la raiz del repo):
>   python herramientas/voz/swap_voz_por_hablante.py <toma.mov|mp4> <salida.mov|mp4> --voz alias=voice_id [--voz ...] --tramo alias:ini-fin [--tramo ...] [--sin-quitar-ruido]
>   p. ej.  ... T37.mov T37_voz.mov --voz hector=XXXX --voz patricia=YYYY --tramo hector:5.3-5.8 --tramo patricia:7.4-8.9
> Los tramos (segundos) se sacan de la transcripcion por palabra de la mesa (<proyecto>/_mesa_local/stt/V_T##_v#.json) afinados con silencedetect.
> Cada tramo se corta con unos ms de margen, se convierte con la voz de su alias y se coloca en su sitio; el audio ORIGINAL se silencia solo durante esos
> tramos (el resto, ambiente incluido, se conserva). El video se copia SIN recodificar. Coste: unos 1000 creditos por minuto de audio convertido.
> La clave se lee de ELEVENLABS_API_KEY (entorno de usuario de Windows); nunca se imprime.

Paquetes de terceros: ninguno · Variables de entorno: ELEVENLABS_API_KEY · 77 líneas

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

