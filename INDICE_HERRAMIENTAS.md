# herramientas/ — mesa de prompts y herramientas de producción (Creative)

Aquí vive **todo código propio reutilizable** (Python) que se crea trabajando en un vídeo: medir miradas, mapas de planos,
hojas de contacto, comparativas… Se guarda aquí **en cuanto funciona**, no en la carpeta del vídeo (`trabajo/` queda fuera de git
y se pierde).

## Regla (18 nov 2026)

1. Toda herramienta Python nueva, de cualquier sesión, va en `herramientas/<área>/`, no en `trabajo/videos/Vxx/`.
2. Se escribe **sin rutas fijas**: lee y escribe en el proyecto desde el que se lanza (`cd trabajo/videos/Vxx` y se ejecuta con
   `python ../../../herramientas/<área>/<script>.py ...`). Ayudas comunes en `_comun/pbb.py` (`PROY`, `salida(area)`, `tc`, `sec`).
3. Cada herramienta lleva arriba su docstring con **uso, entradas y salida** y se añade al índice de abajo.
4. Los scripts de un solo lote (un `make_flow_...` por tanda, etc.) no se promueven: van a `_archivo/<proyecto>/` como referencia.
5. Una herramienta descartada (licencia, no funciona) se queda en `_archivo/` con el motivo en el nombre.

**Esta carpeta es un repo de git propio (la mesa de prompts y sus herramientas), no parte del repo `creative`** (que la ignora). Se instala y se actualiza con `python herramientas/mesa.py instalar|actualizar|doctor` (ver `INSTALAR.md`). 

## Cómo se lanzan

```bash
cd "I:/Project Brand Builders/creative/trabajo/videos/V561"
python ../../../herramientas/escalado/escalador_portable/escalar.py <video.mp4>
```

Los resultados salen en `<proyecto>/_salidas/<área>/`. Variables opcionales: `PBB_PROYECTO` (carpeta de trabajo si no es el directorio
actual) y `COMFY_API` (por defecto `http://127.0.0.1:8188`).

## Herramientas activas

### `mirada/` — ARCHIVADA (28 nov 2026)
Correccion y medicion de la mirada con Z-Image + MediaPipe en ComfyUI: descartada, la mirada se resuelve desde el prompt de Omni (reglas «nunca mirar a cámara» y «mirada natural de secundarios»). Los scripts están en `_archivo/mirada_y_cara__DESCARTADO/`.

### `referencia/` — trabajar sobre un vídeo de referencia
- `fotogramas_estables.py --video <mp4> --cortes <cortes.json>` — elige **el fotograma asentado** de cada plano (nunca el de la transición). `--preferir-inicio` devuelve el primero asentado del corte (es la base del swap y el primer frame de la animación); `--tira-composicion` saca qué hay en cuadro al 10/50/90 % de cada plano, para ver si entra gente dentro del plano. Sale el elegido en `--out`, los candidatos, el `.json` con tiempos y caras, y la hoja de contacto.
- `censo_identidades.py --frames <dir con un fotograma por plano>` — **cuánta gente hay en cada plano y quién es quien**: caras YuNet, matriz de similitud SFace, agrupación por umbrales y tiras de caras principales y secundarias. Con `--compara 5 6 8` responde «¿esta persona del plano X es la misma del Y?» usando todos los frames candidatos (max y media) y una tira grande.
- `cortes_internos.py --video <mp4> --cortes <cortes.json>` — mide los cortes que hay **dentro del fichero** y los contrasta con el mapa de tomas del director: sale qué cortes suyos existen de verdad en el vídeo y qué cambios hay dentro de una toma. Un corte duro va en 0,20-0,30 de cambio de color; cambiar la caja del subtítulo o un gesto grande va en 0,10-0,16, así que estos últimos **no son planos nuevos**. Da la tabla, el `.json` y una tira con un fotograma antes y después de cada corte.
- `verifica_fotogramas.py --video <mp4> --frames <dir> --json <frames_XX.json>` — el control de los frames ya elegidos: **cada fichero se busca en el vídeo** y dice su tiempo real, si cae dentro de su corte y si dos tomas están usando el mismo plano. Es la respuesta medida a «esto está duplicado». Tira de tres columnas: el fichero | el vídeo en el tiempo anotado | el vídeo en el tiempo real.
- `hojas_cortes.py <video> <cortes.json>` — parejas de fotogramas antes/después de cada candidato a corte.
- `mapa_visual.py <video> <planos.json>` — un fotograma por plano, con número, timecode y duración, en páginas de 8x5.
- `hojas_fichas.py <video> <planos.json>` — 4 planos por hoja, 6 fotogramas por plano, para fichar.

### `identidad/` — control de los swaps sobre un fotograma (personaje y producto)
Se lanzan desde el proyecto y leen las tarjetas de la mesa (`_mesa_local/items`): la mesa dice qué toma es cada
cual, qué retrato tiene y de qué base sale. Los cuatro trabajan sobre el mismo par de carpetas (`--base-*` y
`--swap-*` / `--out-*`), así que valen para limpios→swap, swap→producto o versión 1→versión 2.
- `control_swap.py --tarjetas "S_T*" --v 1` — **el swap puso la identidad correcta**: similitud SFace de cada cara
  con el retrato de la tarjeta (original → resultado), encuadre de cada cara contra su base y censo de personas.
  Umbral oficial 0,3636, misma persona por encima de 0,49. `--otros T07=2` para una toma en otra versión.
  Da tabla + `_mesa_local/control_swap.json` con FLAG por toma + tira base | resultado.
- `identidad.py --tarjetas "S_T*"` — la **tira para mirar**: RETRATO | cara de la base | cara del resultado,
  recortada y ampliada, por toma. Es lo que se le enseña al director; los números van en `control_swap.py`.
- `control_producto.py --tarjetas "P_T*" --v 1` — **la pasada de producto no tocó a la gente y sí cambió el
  producto**: caras del resultado contra las de su swap (deben salir ≥ 0,60 y en el mismo sitio), señal de rojo
  de marca antes y después (subir = el paquete ya es del color de marca), y un **zoom de la zona del paquete**
  para leer su texto (Nano rompe la letra pequeña). Tabla + `_mesa_local/control_producto.json` +
  `mirar_producto.jpg` + `zoom_pack.jpg`.
- `antes_despues.py --tomas T02 T04 --etiquetas swap producto` — tira a cuadro completo de dos versiones
  cualesquiera. No mide: es para mirar.
- ⚠️ OpenCV 5.1: `FaceRecognizerSF` solo expone `create`, `alignCrop`, `feature`, `match` (no `setAlignMode`,
  `alignAndGetFeature` ni `compare`); `FaceDetectorYN` exige tamaño múltiplo de 32 (352x640). Se usa lo que ya
  trae `referencia/censo_identidades.py` (`detector()`, `modelo()`, `vector()`, `sim()`), que está adaptado.

### `cayenne/` — referencias del producto Cayenne Pepper
- `refs_producto.py <carpeta_del_proyecto>` — copia las referencias del paquete (`trabajo/EMPAQUE_NUEVO/Cayena
  Pepper`: cara de frente y en la mano) y la cápsula de la guía visual a `_mesa_local/media/ref/` del proyecto,
  rebajadas a 2048 px de lado largo (pesan ~2,5 MB y Nano Banana las lee igual). `--solo frente mano capsula`.
  La cápsula se recorta (solo las softgels rojas, sin aguacate ni chiles: esos no deben entrar en el swap).
  Deja una tira de comprobación. Úsalo antes de sembrar tarjetas de pasada de producto.

### `mapa-planos/` — mapa de planos de un clon IA Drama
- `construir_mapa.py` — desde `REFERENCIA/fichas/FICHAS_*.json` saca tomas, duración (habla estimada, mínimo 3 s de Omni), mirada, sustituciones, reparto, escenarios y coste (Omni 0,07 USD/s a 720p). Estima la habla con la fórmula de la skill (la de la skill falla fuera de V458).

### `color/` — igualar el color entre planos y con el original (PASO FIJO de todos los videos)
Regla de Anton (18 nov 2026): **al terminar todas las imágenes de escenas de un vídeo se iguala el color entre planos, y cada plano
recibe arreglos de color similares a su fotograma del original.** Se hace en todos los vídeos y la herramienta se mejora con cada uno.
- `igualar_color.py` (versión 2) — función de color por escena (modo `transporte` 3D por defecto, o `curvas`), piel protegida, residuo por plano
  hacia SU fotograma de referencia (1.0, siempre: es lo que quita los saltos entre planos) y rodilla anti-quemado. Con `--lut` exporta una LUT
  `.cube` por plano y por escena para aplicar a los clips de vídeo: `ffmpeg -i clip.mp4 -vf lut3d=file=clip0001.cube out.mp4` (ya comprobado: reproduce
  la imagen corregida con 0,5/255 de diferencia) o en Premiere (Lumetri > Look / LUT; el MCP de Premiere tiene `apply_lut`).
- `color_nucleo.py` — las funciones (ajuste de escena, residuo, LUT 3D, aplicar LUT, exportar .cube).
- `medir_color.py` — mide paleta, color medio y error de salto entre planos consecutivos contra la referencia. Úsalo siempre para comparar recetas.
- `escenas_desde_mapa.py` — agrupa los planos de `MAPA_PLANOS.json` por escenario y escribe `escenas.json`.
- Convención de nombres: las imágenes generadas se llaman igual que los fotogramas de `REFERENCIA/frames/` (`clip0001.png` ... `clip134a.png`).
- Uso en un clon IA Drama (desde la carpeta del proyecto):
  `python ../../../herramientas/color/escenas_desde_mapa.py MAPA_PLANOS_V561.json > escenas.json`
  `python ../../../herramientas/color/igualar_color.py --generadas STILLS --referencias REFERENCIA/frames --escenas escenas.json --lut --hoja`
  `python ../../../herramientas/color/medir_color.py --referencias REFERENCIA/frames --escenas escenas.json --conjunto sin=STILLS --conjunto corregida=_salidas/color`
- Medido en 4 escenas de V462 (47 planos; menos = mejor): sin corregir paleta 6,34 / color medio 5,60 / error de salto 3,86 (peor 15,2);
  versión 1 (curvas, residuo 0,65 solo si pasa un umbral) 5,51 / 3,74 / 2,62 (peor 9,67); versión 2 (transporte, residuo 1,0 siempre) 5,26 / 3,01 / 1,81 (peor 7,31).
  El error de salto bajó a menos de la mitad y el tono de piel casi no cambia. La paleta tiene un suelo (~5): actores, vestuario y fondos
  distintos al original no se pueden "corregir" con una transformación de color global.
- Descartado: usar la nitidez como pista de profundidad (zona nítida vs desenfocada, `--foco` de la versión 1): mejora de 0,08 en paleta,
  no se puede hornear en una LUT y es más lento. Si se quiere probar profundidad real hace falta un modelo (p. ej. Depth Anything) que ahora no está en ComfyUI.
- Pendiente de generalizar (están en `_archivo/V462/color/`): ajustes de objetos concretos (azul del vestido, perlas, luces rosadas),
  quitar posterizado y ruido (`retoque_p001.py`), color del paquete de Selvia (`match_base.py`, `match_closed.py`) y el balance de
  blancos de planos nuevos (`color_wb_salon.py`).
- Para vídeo: el color de un clip de Omni se puede alejar del de su imagen de partida; cuando haya clips, medir con `medir_color.py` sobre
  fotogramas de los clips y generar la LUT desde el propio clip (todavía no hay herramienta para extraer fotogramas medios de un clip).

## Integrar una cara de swap (ARCHIVADO, 28 nov 2026)
`mascara_cara.py` e `integrar_cara.py` ya no se usan: el swap con Nano Banana 2.1 sale bien sin integrar la cara a mano. Están en `_archivo/mirada_y_cara__DESCARTADO/`.

## Artefacto de revision de planos (revision/)
- `revision/construir_artefacto.py V561 IMAGENES/tanda01_nb21,IMAGENES/tanda02_nb21 [--rev=1]` — monta `trabajo/videos/<V>/artefacto/` (index.html con el manifiesto de los 138 planos
  desde `MAPA_PLANOS`, `ref/` y `ours/` en JPG 720 px) a partir de la plantilla de la skill drama-ad-machine. Se publica con Artifact (db) y las tandas nuevas se anaden
  republicando solo index.html y los ficheros nuevos.

- `revision/construir_artefacto_clips.py V561 P001-P012 [--coleccion=clips] [--sin=P082]` — artefacto de CLIPS: referencia recortada y toma de Omni lado a lado y sincronizadas, con check/cruz (plantilla `template_clips.html`).
  Recodifica a 360 px (unos 0,15 MB por clip). Publicar con Artifact (db); salida en `trabajo/videos/<V>/artefacto_clips/`.

## Tomas de Omni (omni/)
- `omni/preparar_tomas.py V561 [primero] [ultimo]` — escribe el prompt de la toma de cada plano (estructura de la empresa + estrategia validada de Lino del 14 nov) a partir de `MAPA_FINAL_<V>.json`;
  un modelo de Gemini que VE la imagen redacta personajes, anclas y guion de eventos; saca `TOMAS/prompts/`, `jobs_<plano>.json` y `<plano>.expect.txt`. No lanza nada a Omni.

- `video/subs_palabra_mov.py --guion g.txt --stt stt_seq.json --dur D --fps 25 --salida x.mov` — subtitulos de UNA palabra en amarillo copiando el original de V810 (Inter Tight Black, mayusculas, contorno negro, sombra, pop-in 1,40/0,87/1,03/1,0, y=979,5): texto del guion, tiempos de la transcripcion de Premiere ya en tiempo de secuencia. ProRes 4444 con alfa. Para otro original hay que medirlo de nuevo.

- `omni/check_prompt_lineas.py [T05 T09] [--campo prompt_final]` — **el prompt de cada toma dice exactamente las
  frases del guion**: compara las `frases[].nuestro` de `mapa_guion_cortes.json` con el `prompt_es` (o
  `prompt_final`) de las tarjetas `_mesa_local/items/V_T*.json`. Saca las líneas del guion que faltan y las frases
  citadas en el prompt que NO están en el guion (variantes escritas de memoria, que pasó en V28 en seis tomas).
  Compara normalizado (acentos, mayúsculas, puntos suspensivos, lo que va entre paréntesis) y partido por sentencias,
  porque el prompt cita dos líneas seguidas. Solo informa: no escribe nada.
- `_archivo/cayenne-V28/` (V28, 17 dic) — `seed_specs_v28.py` escribe los 11 specs de toma a partir del mapa de
  cortes (los `prompt_es` salen de ahí, no de memoria); `corrige_lineas.py` fija las líneas de los specs contra
  `mapa_guion_cortes.json`; `pronuncia_siglas_v28.py` aplica la receta de siglas (deletreo en español + bloque
  PRONUNCIATION) a la tarjeta ya aprobada sin re-sembrar; `escenarios_documento.py` aprueba las escenas como
  documento con su limpio como prueba; `errores_heredados.py` re-aplica las decisiones de errores del original tras
  un `arco_gemini.py --forzar`.
- `omni/fija_refs_frame.py [--dry] [--tomas T01 T02] [--patrones "..."]` — **que la imagen 1 del prompt sea de
  verdad el fotograma aprobado**: lee cada tarjeta `V_T*.json`, busca su fotograma (primero el que la propia tarjeta
  declara en `frame_inicial`, luego `TOMAS/PRODUCTO/{t}_producto_v{v}.png`, luego `TOMAS/SWAP/...`) y, si no está
  entre sus `refs`, lo pone como primera referencia en la tarjeta y en su spec. Comprueba además la numeración: si el
  prompt cita «imagen 3» y solo hay 2 refs, lo avisa (el retrato está ocupando el sitio del fotograma). Sin esto el
  motor inventa otra ropa y otro decorado a partir de los retratos y del texto (costó dos tiradas de T01 en V28).
- `omni/registra_toma.py --id V_T01 [--v 3] [--nota "..."] [--comprobar]` — **devuelve a la mesa una toma que sí se
  generó pero no está en su tarjeta** (busca la tirada en `TAKES/_jobs/` y `TAKES/`, reconstruye salida, resolución,
  coste y prompt, y la registra con estado `pendiente` para que la apruebe el director). Escribe por la API de la mesa
  (`/api/doc/items/<id>`) si responde y si no, escribe la tarjeta; después **verifica** releyendo `/api/state`. Pasó en
  V28 con T01 v3: `generar_tomas.py` acabó bien y Anton no lo veía. Después, `transcribir_tomas.py --item <id>
  --recomparar` rellena el campo `stt` con las palabras ya guardadas, sin gastar.
- `_archivo/cayenne-V28/` (18 dic) — `parcha_prompts_con_frame.py` reescribe los prompts contra el FRAME APROBADO
  medido y añade a todas las tarjetas la cláusula de precedencia («si la ropa o el peinado de la imagen 1 no coinciden,
  manda la imagen 1»); `parcha_bloques_original.py` los reescribe contra el ORIGINAL medido batida a batida (quién
  trae la cuchara, desde qué lado entra, qué hace cada mano) sustituyendo bloques enteros (`Objetos:`, `Eventos,`,
  `Miradas:`); `parcha_t01_v3.py` aplica la regla del producto: **la cápsula blanda se apoya en la lengua y se traga
  con el trago de café, nunca se mastica**, y la entrega es con los dedos, no con la palma. Los tres son idempotentes
  y avisan si el texto que buscan ya no está (eso significa que el prompt cambió por otro lado).
- `_archivo/cayenne-V28/prompt_t01_coreografia.py` — reescribe el prompt de una toma **como coreografía**: sin tiempos
  por acción (bloque `Coreografía:` con las acciones en orden, una por línea) y sin nombrar nada que no esté en el frame
  aprobado. Escribe el prompt completo en la tarjeta y en su spec, y comprueba solo que no queda «cuchara / remueve» ni
  tiempos (`--reviesa` lo imprime). Para reutilizarlo en otra toma: copiar el fichero y cambiar el `PROMPT`.
- `omni/prompt_omni_gemini.py T01 [--video <nuestro clip>] [--brief "lo que pide el director"] [--aplica]` —
  **Gemini escribe el prompt para Omni con el CLIP ORIGINAL delante** (misma familia de modelos): manda
  `CLIPS/orig/T##.mp4` con audio, el frame aprobado y los retratos de la tarjeta, las líneas exactas del mapa de cortes,
  el acting decidido, las reglas de la mesa y los intentos anteriores con su fallo. Devuelve JSON con el prompt listo, el
  acting del original leído (qué mano, desde dónde, qué se tapa), qué está mal en nuestro clip y los riesgos. Guarda
  `_mesa_local/prompts_g/T##.gemini.json`; con `--aplica` lo escribe en la tarjeta solo si pasan las comprobaciones.
  No gasta créditos de vídeo: tokens de Gemini (se imprimen).
- `omni/push_tarjeta_api.py --id V_T01 --campos prompt_es [--secar]` — **empuja a la mesa, por su API, campos que se
  han escrito en el disco de la tarjeta** y lo comprueba releyendo `/api/state`. Se lanza DESPUÉS de cualquier parche que
  escriba `_mesa_local/items/V_T*.json` a mano con la mesa abierta: si no, la mesa puede volver a pintar su copia vieja.
  Con la mesa cerrada avisa y no hace nada.
- `_archivo/cayenne-V28/parcha_t01_manos.py` — arregla el reparto de manos de una toma con dos personas y un objeto
  (V28 T01 v4: **ella** le sube la cápsula a la boca a él y **ella** acaba sosteniendo la taza). Escribe los bloques
  Objetos y Coreografía nombrando cada mano **por su trabajo** («su mano IZQUIERDA, la más cercana a ella, es LA MANO DE
  LA CÁPSULA; su mano DERECHA es LA MANO DE LA TAZA»), con el reparto elegido según la geometría del plano (sin cruzar
  brazos, igual que el original) y un bloque final «Lo que NO pasa en esta toma» que prohíbe los defectos que ya salieron.
  Idempotente y avisa si los bloques que busca han cambiado por otro lado.
- `omni/coreo_tomas.py [--plan] [--ids V_T02 ...] | --todos` — convierte el bloque `Eventos, con estos tiempos:` de las
  tarjetas en `Coreografía:`: **sin segundos**, una acción por línea, en el mismo orden (conserva las frases ya
  aprobadas, solo cambia la forma; las Miradas y la Cámara no se tocan). Si la toma tiene dos personas y un objeto que
  pasa de una a otra, añade el reparto de manos por su TRABAJO y el bloque «Lo que NO pasa». Con la mesa abierta hay que
  empujar después con `omni/push_tarjeta_api.py`. `--plan` no escribe: dice cuántas acciones tiene cada toma y los
  segundos que hacen falta para que quepan (**1,5 s por acción**, lo que midió V28 T01: con 4,8 s y 6 acciones el motor
  siempre sacrificaba una; con 8 s las sacó todas).
- `omni/alargar_toma.py --id V_T01 --duracion 8 [--motivo ...]` — sube la `duracion` con la que se genera una toma y
  guarda el `corte_real_s` del montaje, para que luego se sepa hasta dónde recortar en Premiere. No toca
  `mapa_guion_cortes.json`. Avisa del coste de la tirada (0,07 USD/s a 720p), impide generar más corto que el corte y
  comprueba el cambio en `/api/state`. Es la herramienta que desbloqueó T01: **cuando una toma no saca todas sus
  acciones, casi nunca es el prompt, es que le falta tiempo al motor.**
- `omni/marca_aprobado.py --id V_T02 --v 1 [--motivo ...] [--otra-v 2 --otra-estado corregir] [--revuelve-prompt 1]`
  — **registra la aprobación de una tirada sin tocar la mesa a mano**: lee la tarjeta VIVA en `/api/state`, cambia solo
  el `estado` de esa tirada y lo devuelve por `POST /api/doc/items/<id>`, después de verificarlo. Con
  `--revuelve-prompt` restaura el prompt que realmente usó esa tirada (se usa cuando un arreglo empeoró la toma y se
  decide quedarse con la versión buena; sin eso la tarjeta se queda con el prompt que ya no vale).
- `omni/blinda_moderacion.py --id V_T03 --registro "..." --nota "..."` — añade a la tarjeta el bloque «Contexto de la
  escena (para la moderación)»: dice quiénes son los personajes y su relación, y que las exclamaciones del guion son
  asombro divertido y no insultos ni contenido adulto. No cambia una palabra del diálogo. Para los `Input blocked:
  sensitive words` de Omni (V28 T03: «Puta madre»), que **no se cobran**: se blinda y se reintenta gratis. Si vuelve a
  bloquear, la vía es Seedance 2.5 Pro (`docs/anexo_reglas/norma-planos-complejos-seedance.md`), y eso se confirma con Anton.
- `_archivo/cayenne-V28/parcha_t06_t07_t10.py` — tres correcciones localizadas medidas en tira (18 dic): **contar con
  los dedos** en lugar de describir la mano quieta, **subir el paquete y sostenerlo arriba** (el coreo clonaba el frame
  inicial, no el batido del original que lo levanta), y **cerrar la puerta y volver a mirar a cámara** (el remate del
  gag, que el prompt prohibía). Sustitución exacta de
  texto: si no encuentra el fragmento, avisa y no toca nada. **Saldo: colaron T07 y T10; la de T06 se revirtió con
  `omni/marca_aprobado.py --revuelve-prompt`** — la v1 ya era buena (cuatro dedos) y la v2 trajo un microcorte.

## Medir los rótulos de un original (referencia/)

- `referencia/medir_rotulos_original.py --video REF/<V>_Reference.mp4 --mapa mapa_guion_cortes.json --salida-stills STILLS/refs_rotulos`
  — recorre los cortes del mapa a 10/30/50/70/90 % y **localiza los rótulos quemados**: cajas claras de subtítulo y
  tarjetas de color (la tarjeta roja de headline), con su banda de filas, su centro como `cy` (el tanto por ciento de la
  altura que piden los renderizadores) y el color dominante del texto. Es el paso previo a ajustar
  `video/subs_cajas_mov.py` o una tarjeta: **si el original es otro, se vuelve a medir**, los defaults de esos scripts son
  de otros anuncios. Deja los fotogramas medidos para mirarlos.
- `referencia/medir_caja.py STILLS/refs_rotulos/T07_10.png [--banda 0.45,0.62] [--tipo oscuro]` — sobre UN fotograma:
  rectángulo exacto de cada caja (bbox, w×h, radio de esquina por perfil de filas, color de relleno), y del texto de
  dentro: bbox por **línea**, alto, paso entre líneas y rellenos (izq/der/arriba/abajo). `--tipo clara` = caja blanca con
  texto negro; `--tipo oscuro` = caja de color con texto claro (la tarjeta roja). Para pasar a 1080x1920 se multiplica
  por 1080/ancho del fotograma.
- `premiere/cortar_por_cortes.py <cortes_secuencia.json> <cues.json>` — **puerta dura antes de renderizar**: un
  subtítulo nunca cruza un corte de la secuencia de Premiere, aunque el habla sí cruze (una frase puede ir sobre dos
  trozos del mismo clip, como el «gracias» de V498). Parte la cue en el corte (nunca en un hueco de >0,12 s entre palabras:
  ahí se deja cruzar) y **ninguna mitad baja de 3 palabras ni de 1,10 s**. Con `--fix` reescribe el `.json` de cues y
  avisa de lo que no ha podido arreglar. (V28: partió la cue de T05 «…vasos: sueltan…» en su corte 23,5833.)

## Revisión de tomas en tiras (video/)

- `video/tira_toma.py <video> [--dos <otro video>] --segundos 3.0,3.6 [--etiquetas a|b] [--alto 780] [--salida x.jpg]`
  — tira de fotogramas de UN vídeo, o de DOS alineados por el mismo segundo (la toma contra su referencia). Es lo que
  hay que mirar para juzgar el acting: la entrega de un objeto, si la mano sube a la boca, si el trago cae dentro del
  corte. Rótulo con Arial Bold del sistema (con ffmpeg `drawtext` revienta por Fontconfig).
- `video/hoja_imagenes.py --patron "TOMAS/PRODUCTO/{t}_producto_v1.png" --tomas T01 T04 [--columnas 4] [--ancho 300]`
  (o `--imagenes a.png b.png`) — hoja de contacto de imágenes sueltas con su rótulo: los fotogramas que van a entrar
  en el motor, los retratos del CAST, las variantes de un swap. Con `.mp4` saca su segundo 0,2. No mide nada: es para
  comprobar de una vez que lo que se aprobó es lo que se envía.
- `_archivo/cayenne-V28/tiras_lote.py [T05,T06,...]` — saca de una vez la tira de verificación de varias tomas, cada una
  contra su corte original (`CLIPS/orig/T0n.mp4`): los seis segundos se reparten sobre la duración del ORIGINAL, que es
  el clip más corto, así el par cuadra en los dos. Lee los tiempos de `mapa_guion_cortes.json` y del propio mp4.

## Voz (voz/)
- `voz/cambiar_voz.py <toma.mp4> <carpeta> alias=voice_id ...` — cambia la voz de una toma de Omni con el Voice Changer de ElevenLabs (speech to speech); conserva el tiempo y el labial, copia el video sin recodificar. ~1000 creditos por minuto de audio y voz.
- `voz/muestra_voz.py <salida.wav> <clip>:<ini>-<fin> ...` — junta trozos de voz de varias tomas (tiempos de las transcripciones por palabra de la mesa) en un wav de muestra para clonar una voz con `clonar_voz_y_vo.py`.
- `voz/swap_voz_por_hablante.py <toma> <salida> --voz alias=voice_id ... --tramo alias:ini-fin ...` — cambia la voz de cada hablante de una toma (Voice Changer de ElevenLabs) tramo a tramo, tambien con dos personajes en la misma toma; silencia el audio original solo bajo esos tramos y copia el video sin recodificar. ~1000 creditos por minuto convertido.

- `omni/lanzar_tomas.py V561 [res] [--saltar ...]` — lanza las tomas de Omni una detras de otra (sin repetir) hasta agotar la cuota; registro en `TOMAS/log_lanzamiento.txt`.
- `omni/rehacer_tomas_v561.py P005 P009 ...` — rehace UNA vez cada toma con el prompt corregido a mano (acting del original) y guarda la anterior como `_v<n>`.

## V648 (26 nov): sin mesa, jobs a mano
- `video/seedance_lote.py <lote.json> [--solo T10]` — Seedance 2.5 Pro por Magnific SIN node (Python): sube las refs, lanza el lote en paralelo, espera y baja el mp4; salta lo que ya existe. Sin musica ni efectos. ~0,55 $/s a 720p (estimado). Pensado para PCs sin node ni winget.
- `audio/aislar_voz.py <clip.mp4>` — aisla la voz de un clip con ElevenLabs Voice Isolator y la pega SIN tocar el video (`<clip>_limpio.mp4`). Gasta creditos por minuto de audio.
- `video/extraer_frames_cortes.py <video> <cortes.json> <salida>` — fotogramas ini/med/fin de cada corte de Premiere y hojas de contacto numeradas (C##, tiempos).
- `_archivo/V739/` — lote del V739: `jobs_producto.py` (Nano Banana 2.1: bolsa Resilia -> Selvia y comino negro -> semilla de calabaza en los cortes que lo muestran) `jobs_omni.py` (Omni 720p inicio->fin, 3 s por corte; descartado), `bucle_integracion.py` + `lanzar_bucle.py` (Nano Banana 2.1 con guia de tamano magenta: Gemini escribe el prompt, NB genera, Gemini critica y mide el tamano de la bolsa; es el metodo que funciono), `jobs_producto_v2.py`, `revisar_integracion_gemini.py` y `jobs_omni_simple.py` (Omni 720p, UNA imagen por corte, animacion simple de 3 s; el que se uso).
- `video/bucle_edicion_nb.py` (V741, 9 dic) — edita UN fotograma con Nano Banana 2.1: modo `bolsa` (guia magenta + packshot, mide tamano) o `libre` (ingredientes, capsulas negras, tarjetas); Gemini escribe el prompt y critica; quita los rotulos REEMPLAZAR. Lanzador del lote: `_archivo/V741/lanzar_imagenes.py`.
- `_archivo/V648/` — scripts de un solo lote del V648 (jobs de Omni, limpieza, swaps, paquetes, mapa de planos, tiras de revision). `mapa_broll.py` hace el mapa completo de cortes; `tira_tomas.py` una fila de fotogramas por clip.
- Receta de paquetes en mano (escala real ~15x25 cm con refs de escala; quitar envases y describir donde va cada pack; mujeres mexicanas: cara generada + swap en un solo paso desde el original): memoria `regla-producto-quitar-y-describir-colocacion`.

## Archivo (`_archivo/`)
- `klein_mirada__DESCARTADO_licencia_no_comercial.py` — Flux 2 Klein 9B: licencia no comercial, descartado el 18 nov.
- `V462/` — copia de los 136 scripts de V462 (12-17 nov), ordenados por tema, con `INDICE.txt`. Llevan rutas de V462: referencia, no
  herramientas listas. `klein_texto.py` (en `empaque-pouch/`) usa también Klein, por lo que tiene el mismo problema de licencia.

## Voz en off, QC, comparativa y escalado (V561, 19 nov)
- `omni/rehacer_lote.py V561 <correcciones.json> [--res=360p] [--res-plano P=1080p] [--solo-res P1,P2]` — rehace UNA vez cada toma indicada (events, emotion, gaze, dur, hablante, camera, ref|refs); la anterior pasa a `_v<n>`. Con `refs` pasa varios fotogramas (primer fotograma + pose final + foto del paquete).
- `omni/generar_vo_omni.py V561 lineas.json <primer_fotograma.png>` — voz en off de la narradora como tomas de Omni (ella dice cada frase a camara con acting; en edicion se usa solo el audio).
- `voz/clonar_voz_y_vo.py` — clona una voz con ElevenLabs y genera VO con v3. Probado con Mari de Omni y descartado (la voz no se parece).
- `qc/qc_stt_tomas.py V561` — QC de voz de todas las tomas con ElevenLabs STT contra la frase esperada; informe en `QC/`.
- `comparativa/comparar_planos.py V561` — side by side plano a plano (referencia izquierda | nuestra toma derecha), sin pod; salida en `COMPARATIVA/`.
- `artefactos/mesa_de_prompts/aprobados_imagenes.py [--todo|<id>]`: las imagenes APROBADAS en la mesa (selfies, hojas de personaje, escenarios, paquete) pasan solas a `CAST/` o `ENV/` con el nombre de V565 (`<n>_front.png`, `<n>_sheet.png` + copia por version `_retrato_vN`/`_sheet_vN`; el anterior vigente va a `_retirados/`, nada se borra). Lo llama el servidor de la mesa al guardar una tarjeta (30 nov 2026). Campo `archivo` de la tarjeta = nombre de fichero si no es el id.
- `artefactos/mesa_de_prompts/visor_gemini.py T01 [T02 ...] [--modelo gemini-3.5-flash] [--forzar] [--solo ciega|contexto]`: SEGUNDO VISOR IA de una toma (1 dic 2026). Manda el corte original con audio (`CLIPS/orig/T##.mp4`) a un modelo de Google (API de AI Studio, clave `GEMINI_API_KEY` de `.env`) en dos pasadas con el mismo esquema de ficha: CIEGA (solo el clip) y CON CONTEXTO (historia de `_mesa_local/criterio_proyecto.md` + dialogos original/guion + tomas vecinas). Guarda `CLIPS/mapa/T##.visor_gemini.json` con tokens. Se compara con la lectura de Claude y con el ojo del director; el resumen va en el campo `ficha_ia` de la tarjeta (la pagina lo pinta arriba). Si Gemini bloquea una pasada por contenido, queda como `bloqueada`.
- `escalado/escalador_portable/escalar.py <video.mp4>` — **escalador portable sin ComfyUI** (28 nov 2026): el mismo metodo (receta de "upscale basic": 65 % Nomos ONNX + 35 % lanczos + grano) con onnxruntime-directml, vale en AMD/NVIDIA/Intel/CPU; prepara su propio .venv; `--probar` y `--info` comprueban la PC; pagina de prueba con `ABRIR_ESCALADOR.bat`. Es el ESTANDAR del boton Aprobado (`aprobados.py`; `MESA_ESCALADOR=comfy` vuelve a Comfy). `comparar.py` compara varias versiones lado a lado. Instrucciones para otro Claude: `escalado/escalador_portable/LEEME.md`. Paquete: `trabajo/paquetes_portables/escalador_portable.zip`.
- `escalado/escalar_comfy.py <video> <salida> <modelo> <ancho>` — flujo "upscale basic" de ComfyUI (2xNomosUni + lanczos), el que se uso en V462. `escalado/escalar_finales.py V561` (y `escalar_mesa.py`, desde el 28 nov 2026 con el escalador portable, ya sin ComfyUI) — deja todas las tomas aprobadas en `FINAL_FINAL_1080/` (360p escaladas, 1080 copiadas). `escalado/escalar_seedvr2.py` y `escalado/escalar_minimax_h3.py` — probados y descartados por lentos (~12 min por clip de 3 s).

- `escalado/pagina_comparar_escalado.py V561`: pagina local Omni 360p vs Nomos 1080p, plano a plano, con pantalla completa.
- `escalado/comparativa_escalado_video.py V561`: side by side EXPORTADO en mp4 (Omni 360p | Nomos 1080p), un clip por plano y uno unido.
- `comparativa/comparar_planos.py V561 --solo360 --panel=720 --out=COMPARATIVA_360`: referencia vs nuestras tomas de 360p solo, paneles a 720.
- `escalado/escalar_wan_lowram.py`: DESCARTADO el 19 nov (cara dibujada, errores al final); se deja como referencia.
- `audio/instalar_demucs.ps1`: crea `trabajo/_tools/venv_demucs` (demucs, librosa, soundfile, torch CPU), aparte del Python del sistema y del de ComfyUI.
- `audio/separar_musica.py <video> <salida>` (con el python del venv): voces fuera con demucs htdemucs y efectos fuera con HPSS; deja `musica.wav`, `vocals.wav`, `no_vocals.wav` y `efectos.wav`.
- `audio/identificar_musica_shazam.py <musica.wav> [--paso=15] [--dur=12]` (python del sistema, `python -m pip install --user shazamio`): pasa tramos de la musica separada por Shazam y lista titulo y artista por tramo; sirve para encontrar la cancion de una referencia.
- `audio/separar_stems_demucs.py <audio> <salida> [--modelo htdemucs_ft] [--prefijo V569]` (con el python del venv): los 4 stems de demucs (vocals, drums, bass, other) y dos mezclas de musica para elegir de oido: A = bass+other (sin bateria, mas limpia) y B = con bateria.
- `audio/alinear_musica.py <wav> <salida> --quitar=70-72`: quita los tramos que la secuencia cortó del original (fundido de 20 ms) para alinear la música con el timeline.
- `video/recodificar_edicion.py <carpeta> [--mbps 20] [--gop 12]`: recodifica los mp4 de una carpeta (p. ej. `APROBADOS_1080`) para editar en Premiere: un fotograma clave cada 12 y tope de bitrate (los escalados salían con 1 solo fotograma clave y 60-115 Mb/s, y Premiere iba a tirones). Valida los fotogramas, deja el original en `<carpeta>_ORIG` y el nuevo con el mismo nombre. Cierra Premiere antes. Pendiente integrarla en la mesa.
- `video/placa_final_alfa.py <salida.mov> [--copy copy.json]`: placa final (titulo de marca, 3 cajas con check, CTA neon y flechas) en ProRes 4444 con alfa, 1080x1920 25 fps; clon de la de V569 con copy de Selvia, copy editable por JSON.
- `video/docs/PROTOCOLO_VIDEO_LARGO_OMNI.pdf` (+ `PROMPT_EJEMPLO_HOOK_V735_v8d.txt`): PROTOCOLO BASE para clonar un vídeo largo (~2 min) con Omni inicio->fin y acting controlado, cerrado en V735. Leerlo ANTES de empezar un vídeo largo nuevo; las plantillas de scripts están en `_archivo/V735/` (generador del PDF: `_archivo/V735/pdf_protocolo.py`).
- `video/subs_original_mov.py --cues <x_cues.txt> --agrupar --hook-hasta <s> --hook-texto "..." --salida <x.mov> --dur <s> --fps 24 [--ancho 720 --alto 1280]`: subtitulos con el estilo EXACTO del original de V735 (medido sobre su referencia): hook en caja blanca redondeada con texto negro Montserrat Medium y emoji, cuerpo en blanco con contorno negro fino en 2 lineas al 70 % de la altura; .mov ProRes 4444 con alfa. Los cues salen de subs_karaoke_mov.py (sin --manda-guion: los subtitulos siguen al audio) y se agrupan por sentido. Si otro original usa otro estilo, hay que medirlo de nuevo.
- `video/subs_cajas_mov.py --cues <x_cues.txt> --salida <x.mov> --dur <s> --fps 25 [--rojas N]`: subtítulos en caja blanca con letra negra (Proxima Nova Bold, estilo V720/V741) en un .mov ProRes 4444 con alfa; los cues (texto y tiempos, cortados a mano por sentido y clavados en los cortes) salen de `subs_karaoke_mov.py --grupos ... --cortes ...`. Guía completa de reglas y método: `video/docs/SUBTITULOS_GUIA_COMPLETA.md`.
- `video/subs_original_caja_gris_mov.py --cues <x_cues.txt> --salida <x.mov> --dur <s> --fps 30 --ancho 1080 --alto 1920`: subtítulos con el estilo del ORIGINAL de V786 (texto blanco Open Sans Bold sobre caja gris oscura translúcida, una por línea, centro al 77 % de la altura; medido a 720x1280 y escalado). Mismas entradas que `subs_cajas_mov.py`. Si el original es otro, se mide de nuevo.
- `video/rotulos_ref_mov.py --plan <rotulos_plan.json> --dur <s> --fps 25 --salida <x.mov>` — **la capa de rótulos para un vídeo generado de cero** (no hay rótulos quemados que tapar): un .mov ProRes 4444 con alfa de toda la secuencia, con subtítulos en caja y tarjetas de color al estilo MEDIDO en su original (`referencia/medir_rotulos_*`). El plan lleva `items` `tipo: sub` (UNA caja por subtítulo, que abraza sus 1-2 líneas, con su propio `cy`: el original sube y baja la caja según dónde esté el producto o la cara) y `tipo: tarjeta` (rectángulo de color con texto claro, la tarjeta roja de apertura). Aparecen y desaparecen en seco en su `ini`/`fin`. Los tiempos del plan salen de `premiere/cuerpos_desde_transcripcion.py` + `premiere/cortar_por_cortes.py`. `--calibra "frase del original" --objetivo-ancho <px>` busca el tamaño de letra que reproduce el ancho medido (V28: Arial Bold 59-60 = el original dentro de 2,5 px). Sin `--plan` no gasta nada.
- `video/subs_pildora_mov.py --cues <x_cues.txt> --salida <x.mov> --dur <s> --fps 24 [--nombres Selvia]`: subtitulos con el estilo del original de V775 (medido sobre su referencia y un fotograma 1080x1920): Montserrat Bold 60 blanco, minusculas y sin signos de puntuacion, sobre pildora negra al 50 % (97 px de alto, relleno 14,6, radio 14) centrada al 71 % de la altura, una sola linea; ProRes 4444 con alfa. `--png x.png --texto "..."` saca una cue suelta para compararla con un fotograma. Los cues salen de `premiere/subs_por_sentido.py` (texto del guion sobre los tiempos de Premiere). Si otro original usa otro estilo, hay que medirlo de nuevo.
- `video/rotulo_oferta_mov.py --linea1 "COMPRA 2" --linea2 "LLÉVATE 1 GRATIS" --t1 <s> --t2 <s> --fin <s> --dur <s> --fps 24 --salida <x.mov>`: rotulo de oferta de dos lineas con el estilo del original de V775 (amarillo 238,247,16, Montserrat ExtraBold en mayusculas, sombra suave, sin caja, arriba; la linea 1 entra subiendo en 0,35 s y la 2 se funde y va creciendo); .mov ProRes 4444 con alfa de toda la secuencia para soltarlo en el segundo 0. `--png T x.png` saca el fotograma de un instante. Alturas medidas exactas, anchos a ±6 %.
- `video/verificar_subs_cortes.py <subs.mov> <cortes.json> --fps 25`: mide sobre el canal alfa del .mov a cuántos fotogramas de un corte cae cada cambio de texto.
- `video/subs_karaoke_mov.py --guion <guion.txt> --stt <elevenlabs.json> --salida <x.mov> [--dur s] [--prueba 20-40]`: subtítulos karaoke (palabra que suena en amarillo, Montserrat ExtraBold, contorno negro, 1-4 palabras) en un .mov ProRes 4444 con transparencia, texto del guion y tiempos de la transcripción de la mezcla final; solo subtitula lo que suena y avisa de lo que no. Estilo copiado del original de V565. Vale para cualquier proyecto: el guion lleva lineas `PERSONAJE: frase`; el `--stt` es JSON con `words[text,start,end]` (de una transcripcion de Premiere se convierte `start+duration`); `--fps 24` si la secuencia es de 24; la marca (Selvia) manda el guion aunque el transcriptor oiga otra cosa; `70%` se subtitula `70 por ciento`.
- `exr/placa_a_comfy.py <placa.exr> <nombre_salida> [--capa ..] [--canvas 2304x1296]`: deja una placa EXR (de Premiere/Photoshop, con capas) lista para ComfyUI: apila las capas, quita barras negras, recupera los píxeles fuera del cuadro y monta el lienzo 16:9 exacto (múltiplo de 16) en float32, más `<nombre>_mascara.png` (blanco = lo que hay que generar). Instala OpenImageIO solo en `exr/_libs/` la primera vez (fuera de git).
- `exr/compara_generado.py <lienzo.exr> <mascara.png> <generado.exr> [...]`: compara lo que salió de ComfyUI con el lienzo de entrada: cuánto tocó de la placa (debería ser 0 %), cómo quedó el relleno y dónde está la costura; escribe un preview PNG. Úsala para saber QUÉ falla antes de tocar parámetros.
- `artefactos/mesa_de_prompts/transcribir_tomas.py [--todo|--item V_T05|--informe|--recomparar]`: transcribe cada clip de la mesa con tiempos por palabra (ElevenLabs Scribe) y lo compara con el dialogo que debia decir (completo / faltan frases / sobran = alucinaciones, se ignoran); el servidor lo hace solo en segundo plano. `--informe` = guion completo contra los clips aprobados (chip «Guion» de la cabecera).
- `artefactos/mesa_de_prompts/aprender_criterios.py`: cruza las transcripciones con lo que se aprueba o corrige y saca el informe `criterios_aprendidos.md` (rasgos del audio + motivos de las correcciones). Hallazgo: el audio no predice la aprobacion; los motivos son de acting y visuales.
- `audio/../premiere/extraer_vo_audio.py V561`: audio de cada toma de VO de Omni a wav (`VOICE/VO_OMNI_AUDIO/`), para importarlo en Premiere.
- `comfy/ver_nodos.py <salida.txt> <Nodo...>`: vuelca la definición de nodos de ComfyUI local por API.
- `sistema/diagnostico_pc.ps1 [segundos]`: GPU, CPU, discos, energía, errores de Windows (WHEA, nvlddmkm) y muestreo de temperatura/reloj mientras se reproduce en Premiere; salida en `trabajo/_tools/diagnostico_pc.txt`.
- `sistema/sonda_video.ps1 <vídeos...>`: códec, perfil, píxel, resolución y bitrate de cada vídeo (para ver si Premiere los decodifica por GPU o CPU).
- `sistema/tamanos_carpeta.ps1 <carpeta> <salida.txt>`: tamaño en MB de cada fichero y total.
- `sistema/leer_docx.py <archivo.docx> [max caracteres]`: el TEXTO de un .docx con solo stdlib (zipfile + re). Para leer los `Guion - V<n>.docx` y `Comparativa - V<n>.docx` de `00_BRIEF` cuando python-docx no está instalado en la PC.
- `comparativa/comparar_final_vs_referencia.py <config.json>`: side by side por clip del vídeo final (derecha) contra el original (izquierda), alineado con DTW; versión local (Windows) del skill `comparativa-side-by-side`. `comparativa/hoja_comparativa.py <carpeta> <V>`: hoja de contactos y resumen de clips con ritmo distinto. `comparativa/hoja_puntos.py <carpeta> <V> <t1,t2,...> [--lado=ref] [--salida=x.png]`: hoja de contactos en instantes concretos del final (o del original con `--lado=ref`), para comprobar rótulos y gráficos. `sistema/info_ficheros.ps1 <lista.txt> <salida.txt>`: fecha, tamaño y duración de ficheros (rutas con espacios).
- `premiere/generar_srt_subs.py <lineas.json> <salida.srt>`: SRT de subtítulos cortos en mayúsculas (2-3 palabras por cue) a partir de líneas con tiempos.
- `premiere/escalonar_clips_por_pistas.jsx` (guion ExtendScript, 30 nov 2026): deja cada clip de la secuencia ACTIVA en su propia
  pista — desvincula los pares vídeo+audio, crea las pistas V/A nuevas que falten al final y mueve cada clip a una pista distinta
  SIN tocar su segundo de inicio; las pistas originales quedan vacías. Se ejecuta en Premiere: Archivo > Guiones > Ejecutar archivo de
  guion... Sirve para preparar la secuencia antes de «Coincidencia automática de pistas» (Auto Match Tracks). Guardar antes de lanzarlo.
- `premiere/subs_por_sentido.py <config.json>`: SRT cortado POR SENTIDO (reglas de `conocimiento/formacion/SEGMENTACION-SUBTITULOS.md`) desde una única transcripción de Premiere (VO y diálogo juntos). Config: `transcripcion`, `salida`, `informe` y `esperado` opcional (grupos de cues corregidos a mano que se fijan tal cual con los tiempos del audio). Corrige nombres propios y cifras y deja un informe con avisos. `premiere/volcar_transcripcion.py <json> <txt>`: la transcripción de Premiere en un segmento por línea; `premiere/resumir_json.py <json> <txt>`: estructura de un JSON grande.
- `artefactos/mesa_de_prompts/armar_prompt.py T## [--comparar|--ver|--escribir]` — PILOTO (1 dic 2026, V569 T01-T04): expande un spec minimo (`_mesa_local/specs/T##.json`) con la biblioteca del proyecto (`_mesa_local/biblioteca/personajes.json`, `lugares.json`) y los bloques globales (`formulas/bloques.json`) al prompt completo de Omni; `--escribir` lo guarda en `prompt_final` sin pisar ediciones del director. Plan: `artefactos/mesa_de_prompts/PLAN_AHORRO_TOKENS.md`.
- `artefactos/mesa_de_prompts/intentos.py T## [--anotar N --fallo cat --cambio ... --leccion ...] | --todo` — REGISTRO DE INTENTOS (1 dic 2026): una o dos lineas por intento de una toma (estado, nota del director, coste, frases del prompt que cambiaron respecto al intento anterior, calculadas solas) y el diagnostico anotado en `intentos_notas` de la tarjeta; la mesa lo pinta en el bloque plegable «Intentos de esta toma». Se usa antes de reintentar. Detecta reintentos identicos.
- `artefactos/mesa_de_prompts/ver_toma.py T## [--prompt]` — VER UNA TOMA en ~600 tokens (1 dic 2026): titulo, estado, refs, dialogo, ficha_ia, preguntas y respuestas, correcciones, riesgos, tamano del prompt y ultimo resultado, sin abrir la tarjeta (11k tokens en T04). No modifica nada.
- `artefactos/mesa_de_prompts/resumen_planos.py [--solo-escritura] [--desde T10 --hasta T20]` — RESUMEN DE PLANOS (1 dic 2026): una linea por toma (~65 tokens; 38 tomas = ~2,5k) con tiempo, escena, quien y que pasa, dialogo y etapa; se guarda en `_mesa_local/RESUMEN_PLANOS.md` para releerlo tras compactar el chat.
- `imagen/klein_editar_frame.py --imagen F.png --prompt "..." --salida S.png [--semilla N --megapixeles 2.0 --pasos 6 --lora nombre:0.8]` — EDITAR UN FOTOGRAMA CON FLUX 2 KLEIN 9B local (11 dic 2026, prueba LTX/Drama 3, V565): el flujo "1a Image Edit" de Anton en formato API contra el ComfyUI en 127.0.0.1:8188 (ya arrancado); sube una copia con prefijo `claude_` a input, ejecuta y guarda el PNG. Para limpiar personajes de un plano, cambiar un detalle o pasar un escenario a otro ángulo. Klein 9B es NO comercial: solo pruebas.

- `imagen/klein3_editar_frame.py` - FLUX 3 Image Klein local por API: edicion con referencias <ref_image_N> y cajas <obj_N> (ver docstring).
- `imagen/nkd_klein3_generar.py especificacion.json SEMILLA salida.png` - FLUX 3 Klein con los nodos NKD reales, varias referencias y cajas desde un JSON (ver docstring). Bitacora del metodo: `I:\prueba ltx ia drama\planes\16_BITACORA_FLUX3_CONTINUIDAD_ESCENARIOS.md`.

## Vídeo: lecciones de V812 (animado, 15 dic 2026)
- `video/subs_texto_mov.py` — subtítulos de texto blanco con contorno negro, sin caja, desde un `.srt` a `.mov` ProRes 4444 con alfa; estilo parametrizado (V812: Poppins Medium 41, contorno 3,4, centro 67,1 %, ancho máx 560, medido sobre 720x1280 y escalado). Una línea; dos solo si no cabe.
- `video/clavar_bordes.py` — deja el primer y el último fotograma de un clip de Omni (inicio->fin) idénticos a dos imágenes dadas, mezclando 6 fotogramas; sale a 1080x1920, 25 fps, sin audio. Imprime el error de borde.
- `video/calco_objeto.py` — pega un objeto editado UNA vez sobre un plano siguiendo su movimiento (SIFT + ECC + máscara de manos). **Descartado en V812** por resultado (el paquete mejor se anima por prompt desde el fotograma inicial); se deja como referencia.
- `_archivo/V812/cues_v812.py` — alinea el guion con el JSON de transcripción de Premiere y corta cues por sentido (guion palabra por palabra, partidos hasta que quepan en una línea, ajustados a los cortes de la secuencia).
- `imagen/relight_paquete_4k.py --imagen X --salida D --luces ventana,estudio` — re-ilumina un render de paquete (Cayenne) a 4K con Nano Banana conservando el texto; luego se verifica contra el original.
- `imagen/paquete_en_mano.py --pack IMG --caja x0,y0,x1,y1 --salida DIR` — paquete en la mano frente a caja de carton (foto de movil) en 4 vistas (frente, tres cuartos, cerca, lejos) a 4K; sin cara trasera.
- `video/vo_tiempos_tomas.py`: mide la cadencia de cada toma con ElevenLabs y calcula la duración del clip Omni (ceil(0,75 x habla + 0,3)); entrada TAKES/vo/plan_tomas.json del proyecto.
- `video/acting_tomas.py`: Gemini describe el acting del original por toma (QC/acting_T##.md); entrada TAKES/vo/plan_tomas.json.
- `video/subs_karaoke_mov.py`: ahora admite `--fontname --fontfile --bold --italic --contorno --sombra --espaciado` para clonar el estilo de subtitulos de un original (V1 Cayenne: Bebas Neue cursiva, verde 99FB06).
