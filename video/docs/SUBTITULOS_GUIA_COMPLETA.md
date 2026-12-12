# Subtítulos: guía completa (todos los tipos, y cómo copiar exacto los del original)

Cubre **todos** los estilos de subtítulo que hacemos, cada uno con sus reglas, sus herramientas y su método paso a paso:

- **A.** Cajas blancas en `.mov` (V720, V741).
- **B.** Karaoke amarillo en `.mov` (V565).
- **C.** Copia exacta del estilo del original, medido (V735: hook en caja + cuerpo con contorno).
- **D.** Subtítulos quemados estándar con `.ass` (Proxima Nova, calibrado contra V30.2; redoblaje automático).
- **E.** `.srt` para Premiere (cortado por sentido, sin estilo).
- **F.** Estilo de la pista nativa de subtítulos de Premiere (V462).
- **G.** Cómo se mide el estilo de un original para copiarlo al píxel (vale para A, C y D).

Todo es local: **coste 0 $** (CPU). Los comandos se lanzan **desde la raíz del repo** (`I:\Project Brand Builders\creative`).

---

## 0. Qué estilo uso (decidirlo primero)

1. **Mira la referencia (el original) antes de nada.** La regla de Anton para formatos donde el vídeo se rehace entero: los subtítulos
   son **idénticos a los de la referencia**. Si hay referencia con un estilo propio → **C** (o **A** si es la caja blanca). Solo si
   no hay referencia que igualar rige el estándar (**D**).
2. Para los vídeos de `EDITS` (V727, V729, V741...), Anton pide **cajas** (**A**), aunque diga «subs» o incluso «karaoke». Lo que
   él llama «karaoke» es el **flujo de cortes por sentido**, no el aspecto amarillo (memoria `regla-subs-siempre-cajas`). Si pide
   explícitamente el karaoke amarillo y hay duda, se pregunta una vez.
3. **Antes de generar cualquier subtítulo, se le pide a Anton el SRT (o JSON) de la transcripción de Premiere** con los tiempos y se
   espera a que lo pase (memoria `regla-subs-siempre-pedir-srt-premiere`). No se arranca con el STT propio ni con el `.srt` viejo de
   `02_BASE`. El texto sale del guion; la transcripción solo da tiempos.
4. Todos los estilos comparten las **reglas de contenido y de corte** de la sección 1.

---

## 1. Reglas comunes (valen para A, B, C, D y E)

### 1.1 Texto

- **El texto manda el guion**, no la transcripción. La transcripción de Premiere o de ElevenLabs solo da los tiempos; se compara
  con el guion palabra por palabra antes de entregar (nunca fiarse de la transcripción de Premiere). Ejemplo real de V741:
  «Celia Ajenjo no es negra» → «Selvia: ajenjo, nuez negra»; «fermentando» → «fermentándote»; «inflándose» → «inflándote».
- Salvedad histórica: en el estándar de redoblaje (D) la regla vieja decía «los subtítulos siguen al audio, no al guion» (si el VO
  se desvía del docx, se subtitula lo que suena). Con `--manda-guion` el script de karaoke hace lo contrario cuando suena otra
  palabra. Criterio actual de Anton: **guion manda, pero siempre coincide con lo que se oye** («dos cápsulas», nunca «tres»; «ajenjo»,
  nunca «ajo»). Si guion y voz difieren de verdad, se avisa a Anton en vez de elegir.
- **Minúsculas normales, nunca todo en MAYÚSCULAS.** Mayúscula solo al empezar oración (tras punto, `?`, `!`), en párrafo nuevo y en
  nombres propios (Selvia). Razón: en Premiere él pasa a mayúsculas con un botón; al revés no se puede. Excepción: solo si el
  original va en mayúsculas de verdad (`--mayus`).
  ⚠️ `premiere/generar_srt_subs.py` y `premiere/subs_desde_transcripcion.py` siguen haciendo `.upper()`: un `.srt` salido de ellos
  se convierte a minúsculas antes de entregarlo (o se usa `subs_por_sentido.py`, que ya no las pone).
- **Cifras y fechas en números** (`14 días`, `2015`, `15`, `28`), salvo que la referencia haga otra cosa. «Día uno», «dos cápsulas»
  se quedan como las escribe el guion.
- **«biofilm» sin acento** en subtítulos y rótulos.
- **No se cambia ninguna palabra ni su orden**: solo cambian saltos de línea y cortes de cue. Lo que el guion tiene y no suena, no se
  subtitula. Nombres de marca (Selvia): manda el guion aunque el transcriptor oiga «Serbia», «Celia», «Silvia».
- Los hooks también llevan subtítulos. Los subtítulos **coinciden siempre con el VO**; si los generó Claude, se revisan contra el audio.

### 1.2 Cortes por sentido (a mano)

Fuente: `conocimiento/formacion/SEGMENTACION-SUBTITULOS.md` (guía de Anton, 24-25 nov 2026).

- **9:16: de 3 a 6 palabras por cue**, 1-2 líneas (máximo 2 siempre). Se permite pasarse solo en frase indivisible (en V741: «Vas al
  baño más de lo normal.» y «un atracón, ya no se te infla», 7 palabras).
- **Duración de 1 a 6 s.** Menos de 1 s parpadea; más de 6 s se parte en dos cues con sentido.
- **Ningún cue acaba en conector**: artículo, preposición, conjunción, pronombre átono, auxiliar, «no», «muy», «más»… ni en `, y`.
  Se corta **antes** del conector. El cue **empieza** por el artículo, la preposición o el conector y **acaba** en palabra con
  contenido, nunca al revés. Tampoco se parte `noventa | y cinco`.
- **Bloques indivisibles** (mismo cue y misma línea): artículo + sustantivo (`las cápsulas`), preposición + complemento (`de Selvia`),
  sujeto corto + verbo, auxiliar + verbo (`va a tomar`), número + lo contado (`2 veces`, `14 días`), sustantivo + adjetivo
  (`cápsulas blandas`), adverbio + lo que modifica, pronombre + verbo (`te lo explicaron`), nombre + apellido / marca + producto,
  cifra + unidad, «no» + verbo.
- **Dónde sí cortar:** tras coma o punto; antes de `y`, `pero`, `que`, `porque`, `aunque`, `cuando`, `si`; entre oración principal y
  subordinada; entre sujeto completo y predicado largo; antes de un complemento largo.
- **Cada cue se lee suelto y se entiende.** Al final se lee todo en voz alta; lo que haya que releer se rehace.
- **Sin huecos entre subtítulos**, sobre todo en el hook 1 (funciona como headline): si la pausa es corta, el cue se mantiene hasta
  que entra el siguiente.
- Dentro de la **zona segura 4:5** (sobre 1080x1920: de y≈285 a y≈1635) y dentro de los márgenes laterales.
- Ejemplos de corrección (V561): `A PERDER LOS / 30 AÑOS DE / LA GENERACIÓN` → `QUE ME IBA A PERDER / LOS 30 AÑOS / DE LA GENERACIÓN`;
  `SELVIA NO ME / DEVOLVIÓ EL NOVENTA / Y CINCO` → `SELVIA / NO ME DEVOLVIÓ / EL NOVENTA Y CINCO`.

### 1.3 Sincronía con la voz y con los cortes

- El cue **entra con la voz** (nunca antes de la primera palabra, redondeado al fotograma siguiente) y sale al acabar la última
  palabra más ~0,12 s, o cuando entra el siguiente.
- **Los cambios de texto se clavan en los cortes de la secuencia de Premiere**: un cambio de cue a ≤3 fotogramas *antes* de un corte,
  o a ≤6 *después*, se mueve al corte (si no pisa la palabra anterior). De 7 a 10 fotogramas: `REVISAR` a mano. Más lejos: se queda
  donde dice la voz (mitad de frase, es normal).
- **Los cortes son los de Premiere, no los detectados**: inicios de clip de la pista **V1** de la secuencia
  (`get_sequence_structure` del MCP de Premiere). La detección automática no manda.

### 1.4 Formato y entrega

- Siempre **1080x1920 a 25 fps** (24 fps solo si la secuencia es de 24; el script de karaoke tiene `--fps 30` por defecto: **pasar
  siempre `--fps 25`**).
- Los `.mov` son **ProRes 4444 con alfa**, de **la misma duración que la secuencia**; salto limpio entre cues (sin fundidos).
- Entrega en `02_BASE` como `<Vxx>_ES_subs_cajas.mov` (o `_subs_karaoke.mov`, `_subs_original.mov`). **Se importa a Premiere sin
  colocarlo.** Nunca se sobrescribe un clip de Premiere: versión nueva = nombre nuevo (`_v2`).
- No se sube nada a Drive sin pedirlo; el `.docx` y los demás flujos de Drive siguen `rules/drive.md`.

---

## A. Cajas blancas en .mov (V720, V741)

**Aspecto** (medido sobre la referencia de V720, 720x1280, escalado a 1080x1920):

- Caja **blanca** `#FFFFFF`, letra **negra**, **Proxima Nova Bold** 56 px (`trabajo/_tools/fonts/ProximaNova-Bold.otf`).
- Una caja redondeada **por línea**: alto 75 px, radio 12, relleno lateral 13 px.
- Centro del bloque al **58,7 % de la altura** (`y = 1127` de 1920).
- Ancho máximo de caja 980 px; si no cabe se parte en **dos líneas** con el reparto que minimiza la línea más ancha (sin palabra
  huérfana); las dos cajas se tocan, sin hueco.
- **Sin cajas rojas** salvo que la referencia las lleve. En V720 las primeras N cues (el hook) iban en rojo oscuro `#8A0000` con
  letra blanca (`--rojas N`); en V741 no hay → `--rojas 0`.

**Herramientas:** `video/subs_karaoke_mov.py` (solo para sacar los cues), `video/subs_cajas_mov.py` (dibuja), `video/verificar_subs_cortes.py` (mide).

### A.1 Paso a paso

**Paso 1. Cortes (`cortes.json`).** Inicios de clip de V1 de la secuencia, en segundos. V741 (27 cortes):
`[0, 4.4, 8.68, 12.56, 14.8, 17.32, 20.2, 27.04, ... 79.28]`.

**Paso 2. Guion (`guion_texto.txt`).** Una línea por frase con rótulo de personaje y dos puntos; solo lo locutable, sin HOOK/GUION ni
acotaciones. El script ignora líneas que no sean `MAYÚSCULAS: frase`.
```
NARRADOR: ¿Qué pasa de verdad si tomas cinco plantas cada mañana durante 14 días?
NARRADOR: Día uno, te tomas dos cápsulas blandas antes del desayuno.
```
El `.docx` (`00_BRIEF\Guion - Vxx.docx`) se lee descomprimiendo `word/document.xml` (no hay `python-docx`).

**Paso 3. Tiempos (`stt.json`).** De la transcripción de Premiere (`segments[].words[{text,start,duration}]`) se convierte con
`end = start + duration` y `type = "word"`:
```json
{"words":[{"text":"¿Qué","start":0,"end":0.2,"type":"word"},{"text":"pasa","start":0.2,"end":0.4,"type":"word"}]}
```
Si falta una palabra (p. ej. «biofilm») se inserta a mano con los tiempos del audio. Si Anton pasa un `.srt` y el estilo es palabra a
palabra, el tiempo del cue se reparte entre sus palabras.

**Paso 4. Borrador automático** (para leer los avisos):
```
python herramientas/video/subs_karaoke_mov.py --guion EDITS/V741/_subs/guion_texto.txt --stt EDITS/V741/_subs/stt.json --manda-guion --cortes EDITS/V741/_subs/cortes.json --fps 25 --dur 80.36 --salida EDITS/V741/_subs/auto.mov
```
Se lee **entera** la sección «AVISOS DE ALINEACIÓN» de `auto_cues.txt` (palabras mal oídas, guion de más o de menos). El `auto.mov` es
karaoke amarillo y **se descarta**.

**Paso 5. Cortes a mano (`grupos.txt`).** Un cue por línea, aplicando 1.2. Las palabras deben coincidir **una a una y en orden** con
las del guion (el script compara sin puntuación ni mayúsculas); si no, aborta con
`--grupos no coincide con el guion en el cue N` o `--grupos cubre X palabras y el guion alineado tiene Y`.
```
¿Qué pasa de verdad si tomas
cinco plantas cada mañana
durante 14 días?
```
Comprobar cada línea: ¿acaba en conector?, ¿parte un bloque indivisible?, ¿3-6 palabras?, ¿se entiende sola?, ¿1-6 s?

**Paso 6. Cues finales con los cortes clavados:**
```
python herramientas/video/subs_karaoke_mov.py --guion EDITS/V741/_subs/guion_texto.txt --stt EDITS/V741/_subs/stt.json --grupos EDITS/V741/_subs/grupos.txt --manda-guion --cortes EDITS/V741/_subs/cortes.json --fps 25 --dur 80.36 --salida EDITS/V741/_subs/x.mov
```
El entregable de este paso es `x_cues.txt` (cada línea `0:00:01.36 -> 0:00:02.80  texto`, **dos espacios** antes del texto) y `x_cortes.txt`
(una línea por cambio: `EN CORTE`, `AJUSTADO`, `NO CABE`, `REVISAR`). No debe quedar ningún `NO CABE`/`REVISAR` sin resolver; si lo hay,
se mueve el corte entre cues en `grupos.txt` o se acepta que cae en mitad de frase.

**Paso 7. Dibujar y exportar:**
```
python herramientas/video/subs_cajas_mov.py --cues EDITS/V741/_subs/x_cues.txt --salida EDITS/V741/02_BASE/V741_ES_subs_cajas.mov --dur 80.36 --fps 25 --rojas 0
```
El script crea un PNG transparente 1080x1920 por cue, concatena con la duración en fotogramas (los huecos son fotogramas vacíos) y
codifica ProRes 4444 con alfa. Desplaza 10 ms el reparto para que ffmpeg (que redondea el pts hacia abajo) haga caer cada cambio **en
su fotograma**. `--dur` = duración exacta de la secuencia (V741: 80,36 s = 2009 fotogramas). Peso orientativo: 127 MB.
`--png <f.png> --texto "..." [--roja]` saca un PNG de prueba de un solo cue sin renderizar el `.mov`.

**Paso 8. Verificar contra los cortes:**
```
python herramientas/video/verificar_subs_cortes.py EDITS/V741/02_BASE/V741_ES_subs_cajas.mov EDITS/V741/_subs/cortes.json --fps 25
```
Saca el **canal alfa del propio `.mov`** (lo que de verdad se ve), detecta los fotogramas en que cambia el texto y mide la distancia al
corte más cercano. No debe quedar **ningún cambio a 1-6 fotogramas de un corte sin estar en él** (se ven desfasados). V741: 17 exactos,
0 a 1-6, 35 en mitad de frase, 10 de 27 cortes sin cambio de texto.

**Paso 9. Mirar (obligatorio).** Se componen 4-6 fotogramas del `.mov` sobre el vídeo y se miran a tamaño real: uno con caja de una línea,
uno con dos, uno en un corte, el primero y el último. Se mira caja centrada, letra negra legible, nada cortado por los lados, dos cajas
pegadas y que no queden restos de subtítulo viejo.
```
ffmpeg -y -ss 12.9 -i <base.mp4> -ss 12.9 -i <subs.mov> -filter_complex "[0:v][1:v]overlay" -frames:v 1 f.png
```
Ojo: el `base.mp4` de V741 lleva un sub viejo quemado y «REEMPLAZAR»; al componer sobre el base se ven, pero en Premiere los tapan los
clips de V2. Si en la secuencia real aparece un sub viejo, el clip está mal, no el `.mov`.

**Paso 10. Importar a Premiere sin colocar** (`import_media`) y avisar a Anton.

---

## B. Karaoke amarillo en .mov (V565)

Estilo copiado del original de V565 (Tavio). Es el aspecto **por defecto de `subs_karaoke_mov.py`** (el `.mov` que el script genera
directamente). Solo se entrega si el original lleva karaoke o Anton lo pide expresamente (ver sección 0).

**Aspecto:**
- **Montserrat ExtraBold** 84 px (`--tam`), blanco con **contorno negro de 6** y **sombra de 3**; la **palabra que suena va en amarillo
  `F0FF00`** (`--color`) y va saltando de palabra en palabra; el resto, en blanco.
- **1-4 palabras por cue** (`--maxpal 4`), una línea centrada; si el cue pasa de 24 caracteres se parte en dos líneas equilibradas.
- Centro del texto en `y = 1480` de 1920 (el original está al 77 % de la altura) (`--cy`).
- Minúsculas con mayúscula tras punto y en nombres propios; cifras de 2+ dígitos en número (`quince`→15, `doce`→12, `veinte`→20,
  `veintiocho`→28, `diez`→10, `sesenta`→60, `setenta`→70); `70%` suena «70 por ciento» y se subtitula así.
- Fuente: `Montserrat-ExtraBold.ttf` en `C:\Windows\Fonts` (`--fuente <carpeta>` para otra).

**Método:** el mismo de A (pasos 1-6) hasta tener cues, con estas diferencias:
1. Sin `--grupos` el script corta **solo** (fin de frase, coma, pausa >0,55 s, 4 palabras; un cue no acaba en palabra débil, se pasa al
   siguiente; fusiona cues sueltos de una palabra débil con el siguiente). Con `--grupos`, los cortes de Anton.
2. Cada palabra genera su propio evento (la activa en amarillo) con su fotograma de entrada y de salida; las palabras de un mismo cue se
   encadenan sin hueco.
3. Se pasa **siempre `--fps 25`** (el defecto es 30) y `--dur` de la secuencia. `--prueba 20-40` renderiza solo ese tramo para revisar el
   estilo rápido. `--ancho/--alto` cambian el lienzo (1080x1920 por defecto).
4. **El `.mov` de este script es el entregable** (no solo cues): deja además `<salida>.ass` y `<salida>_cues.txt`.
5. **Cómo saca el alfa** (por si hay que depurarlo): el filtro `subtitles` de ffmpeg no deja alfa sobre fondo transparente, así que renderiza
   (1) el color sobre negro y (2) un *matte* en blanco (texto + contorno + sombra al 50 %) y los une con `alphamerge`. El borde
   antialias del color ya viene mezclado con negro, así que no sale halo. Los tiempos se adelantan 10 ms (resolución del `.ass`)
   para que cada evento empiece en su fotograma.
6. Verificación: `verificar_subs_cortes.py` + mirar fotogramas (A.8-A.9). Con karaoke, ver también que la palabra amarilla coincide con
   la voz.

Nota: existen dos copias del script (`video/` y `premiere/`) que no son idénticas; **la de `video/` es la vigente**.
`.claude/skills/redoblaje-video/scripts/subs_karaoke.mjs` es la versión Node del flujo viejo de redoblaje.

---

## C. Copiar EXACTO el estilo del original (V735 como modelo)

Herramienta: `video/subs_original_mov.py`. Sirve cuando el original lleva un estilo propio que no es ni la caja blanca estándar ni el
karaoke. El **estilo concreto de V735** está codificado en el script, **medido sobre `REF/V735_Reference.mp4` (720x1280)**; para otro
original hay que **medirlo de nuevo** (sección G) y editar las constantes.

**Lo que copia V735 (720x1280; todo se escala por `K = ancho/720`):**
- **HOOK** (primer cue): caja blanca redondeada (x 36-683, y 618-773, radio 22), texto negro **Montserrat Medium 41**, hasta **3 líneas**
  centradas, paso de línea 44, ancho máximo de texto 605, con **emoji** (el 🍆 se dibuja como imagen y se pega entre las dos mitades de
  la línea).
- **CUERPO:** texto **blanco con contorno negro fino de 2 px**, **Montserrat Medium 40**, **2 líneas** centradas, paso de línea 42, ancho
  máximo 560, centro del bloque al **70 % de la altura** (y 892 sobre 1280).
- Cambio de cue = salto limpio.

**Método:**
1. Cues desde `subs_karaoke_mov.py` **sin** `--manda-guion` (en este estilo los subtítulos siguen al audio) y `--fps 24` (V735 era de 24 fps).
2. `--agrupar` junta los cues de 1-4 palabras en cues de **2 líneas, 5-8 palabras**, por sentido: nunca cruza un punto; un final de
   frase de 1-2 palabras se pega al cue anterior; corta tras coma si ya hay ≥5 palabras; límite ~3,4 s y 44 caracteres.
3. `--hook-hasta <s>`: los cues que acaban antes de ese segundo forman **un solo cue de hook** (caja blanca); `--hook-texto "..."` fija su
   texto (el emoji va en el texto o con `--emoji`). El hook se comprueba aparte con `--prueba-hook --png prueba.png --texto-prueba "..."`.
4. **Sin huecos:** si la pausa entre cues es ≤0,9 s, el cue se mantiene hasta que entra el siguiente (máx 6 s).
5. Reparto de líneas: primera línea lo más llena posible (como el original), con el menor número de líneas; el resto equilibrado.
6. `--ancho/--alto` escalan todo si la secuencia no es 720x1280. `--cuerpo-tam` fuerza otro tamaño (0 = calibrado).
```
python herramientas/video/subs_original_mov.py --cues x_cues.txt --agrupar --hook-hasta 3.83 --hook-texto "..." --salida V735_ES_subs_original.mov --dur 114.708 --fps 24
```
7. Verificar: la misma frase sobre el mismo fondo que el original (sección G.4), `verificar_subs_cortes.py` con los cortes de Premiere y mirar
   fotogramas.

---

## D. Subtítulos quemados estándar con .ass (Proxima Nova, calibrado contra V30.2)

Es **el único estilo estándar vigente** (aprobado por el usuario el 15 sep 2026; caja de 2 líneas 966x184 frente a 969x185 del original).
Se usa en el redoblaje automático (skill `redoblaje-video`, que quema los subtítulos en `<Vxx>_ES_base_SUBS.mp4` y deja el `.srt`) y
cuando no hay referencia que igualar. **No se pasan parámetros de estilo**: los defaults ya están calibrados; solo se decide la `--cy`.

**Flujo (scripts Node en `.claude/skills/redoblaje-video/scripts/`):**
```
node <skill>/scripts/srt.mjs work/maps/avatar_align.json output/<n>_subs.srt
node <skill>/scripts/subs_ass.mjs --srt output/<n>_subs.srt --ass work/<n>_subs.ass --cy <Y> --fuente work/fonts_bold/ProximaNova-Bold.otf
ffmpeg ... "subtitles=work/<n>_subs.ass:fontsdir=work/fonts_bold" ...
```
`audit_srt.mjs` audita el `.srt` (debe salir limpio); `marcas_srt.mjs` trata los nombres de marca.

**Valores vigentes (los viejos que aparezcan en un manual están mal):**
- Fuente **Proxima Nova Bold**, `--fontname "Proxima Nova Rg"` (la familia interna real; con «Proxima Nova» libass cae en silencio a una
  fuente del sistema).
- `--cuerpo 102`, `--lh 0,912` (avance de 93 px), `--pady 0`, `--padx 19`, `--rad 14`, `--kw 1,225`, `--maxw 1020`, `YCbCr Matrix: None`,
  `srt.mjs --max 46`.
- Caja resultante: **91 px** con una línea, **184 px** con dos, margen lateral mínimo ~31 px.
- **`--cy` por defecto 1485 (77,3 % de la altura).**

**Cómo se elige la `--cy`:**
- Donde estaba el rótulo borrado del RAW: `centro_banda / alto_raw * 1920`, de la banda **medida**, no el default. Sin rótulo en el RAW:
  tercio inferior en zona segura (1485). Si cae sobre la cara del avatar: tercio inferior.
- **Una sola `--cy` para todo el vídeo**, elegida contra el **peor encuadre** (suele ser el CTA con el pack): se saca una tira con 2-3
  alturas sobre producto, cara y lo que vende, y **se miran** antes de fijar. («Ninguno» del detector de banda no significa que no haya
  rótulo: cajas estrechas o centradas no lo disparan; se mira la hoja de contactos.)

**Trampas (todas pasaron):**
1. **La caja salía gris, no blanca:** con `YCbCr Matrix: TV.709` el blanco se renderiza a 235 (el original está en 253). Con `None` sale 255.
2. **`metricas.mjs` sobreestima el ancho un 22,5 %** (calculaba 1159 px donde libass pinta 946): de ahí `--kw 1,225`.
3. **`subs_ass.mjs` solo reparte en 1 o 2 líneas**; si un bloque no cabe en dos dentro de `maxw 1020`, **desborda el cuadro sin avisar**
   (60 caracteres = caja de 1298 px sobre 1080). Lo protege `--max 46`: no se sube «porque parece que cabe». 45 caracteres = caja de
   880 px con 94 px de margen. **Se comprueba el ancho del bloque más largo en el render, no en el `.srt`.**
4. Al acortar a 46 salen bloques de <0,4 s que parpadean: se fusionan **hacia atrás si cierra frase** y **hacia delante si acaba en coma**
   hasta que `audit_srt.mjs` sale limpio.
5. `subs_ass.mjs` reescribe el `.srt` (fines +40 ms, reparto de líneas): es su función; el fallo es acumular pasadas sobre el mismo fichero.
6. Al quemar, `-frames:v` puede truncar el audio: comparar el máster y la versión `_SUBS` (mismos fotogramas y audio).
7. La fuente Bold tiene licencia y **no va en git** (`*.otf` está en `.gitignore`): `trabajo/_tools/fonts/`. Se deja **sola** en
   `work/fonts_bold/`. Se comprueba con `ffmpeg -v debug` que imprime `fontselect: (Proxima Nova Rg, 400, 0) -> ProximaNova-Bold`.
8. **No se cambian estos valores sin enseñárselos antes al usuario.**
9. Estos valores de D vienen de `ESTILO-SUBTITULOS.md` y `rules/video/subtitulos.md` (área de Lino): no se editan desde aquí; se le
   propone a Lino cualquier cambio.

---

## E. .srt para Premiere (sin estilo)

Cuando hace falta un `.srt` (para que el editor lo importe como subtítulos de Premiere, o como paso previo a D). Salida siempre
**UTF-8 con BOM y CRLF**. Herramientas en `herramientas/premiere/`:

- `volcar_transcripcion.py <entrada.json> <salida.txt>`: pasa una transcripción de Premiere a un txt legible (un segmento por línea
  con inicio, fin, hablante y texto; marca con `!` los solapes). Se usa para leerla y compararla con el guion.
- `subs_por_sentido.py <config.json>`: **el que se usa por defecto.** Corta por sentido desde **una** transcripción de Premiere (VO y
  diálogo juntos). Config: `transcripcion`, `salida`, `informe`, `esperado` (opcional). `esperado.json` = grupos de cues **exactos** que
  Anton ya corrigió a mano: se alinean con la transcripción y toman sus tiempos; lo que no está en ningún grupo lo corta un optimizador
  (2-6 palabras, ideal 3-4, nunca acaba en artículo/número/decena+y, evita conjunción/pronombre/preposición, prefiere cortar tras coma y
  antes de preposición/conjunción/que, máx ~30 caracteres). Corrige nombres propios y cifras; deja informe de avisos.
- `subs_desde_transcripcion.py <transcripcion.json> <vo_palabras.json> <vo_clips.json> <salida.srt>`: junta voces diegéticas (transcripción
  de Premiere) y voz en off (tiempos por palabra de cada WAV llevados a la secuencia). Donde la VO va por encima de una voz diegética se
  subtitula **solo la VO**. 1-3 palabras por cue (4 si arrastra un conector). **Pone mayúsculas**: pasar a minúsculas.
- `generar_srt_subs.py <lineas.json> <salida.srt> [--palabras=3] [--chars=22]`: convierte líneas con tiempos en cues cortos (estilo de
  original en mayúsculas, 2-3 palabras). Orientativo; el editor corrige a mano. **Pone mayúsculas**: pasar a minúsculas.
- `aplicar_correcciones_srt.py <config.json>`: aplica solo las correcciones de corte que da Anton («Dice: A / B / C» → «Debe decir: X / Y / Z»;
  cada `/` es un cambio de cue) y no toca nada más; los tiempos se reparten por palabra dentro del tramo original.
- `comprobar_segmentacion_srt.py <srt> [--horizontal]`: **se pasa SIEMPRE antes de entregar.** Avisa de cues que acaban en artículo,
  preposición, conjunción, auxiliar, pronombre, «no» o número; de palabras fuera de 3-6; de duraciones fuera de 1-6 s; de líneas de una sola
  palabra; de huecos; de cues que empiezan en minúscula tras punto. No modifica el texto. No detecta «sustantivo | adjetivo» partido
  (`cápsulas | blandas`) ni «nombre | apellido»: eso se mira a ojo. En horizontal: 35-42 caracteres por línea, máx 2 líneas.

Lista de comprobación del `.srt`: nada en mayúsculas, ningún cue acaba en conector, ningún número separado de su sustantivo, 3-6 palabras,
1-6 s, líneas equilibradas, se lee cada cue suelto en voz alta.

---

## F. Pista nativa de subtítulos de Premiere (V462)

Cuando el editor trabaja con la pista de **subtítulos nativa** de Premiere (no con un `.mov`), el estilo se pone en el panel Propiedades.
Valores **validados por Lino el 17 nov 2026** («la configuración final correcta») copiando el original de V462:

- Fuente **Poppins**, peso **ExtraLight**, tamaño **50**.
- Zona abajo-centro, posición X 0, **Y −259**.
- Relleno blanco `#FFFFFF`; sin trazo; sin fondo.
- Sombra activada: opacidad 77, ángulo 135, distancia 0, tamaño 8,9, desfoque 55.

El tamaño de fuente de Premiere **no equivale a píxeles medidos en el render** (50 en Premiere ≈ el texto del original, no 76 px). Premiere
no deja aplicar estilo de captions por script: se le dan los valores para el panel Propiedades y el Track Style.

---

## G. Cómo se mide el estilo del original para copiarlo exacto

Método de `ESTILO-SUBTITULOS.md` (calibrado al píxel contra V30.2) y de las medidas de V720/V735. Regla de oro: **lo que se juzga mirando, se
mira; el informe de métricas no salva un vídeo que se ve mal.**

1. **Elegir los fotogramas del original** (`ffmpeg -ss <t> -i ref.mp4 -frames:v 1 f.png`) con subtítulo de **una línea**, de **dos**, y uno
   del **hook** si tiene estilo distinto. Se prefieren fotogramas sobre fondo liso o claro y sin otro texto cerca.
2. **Localizar la caja** (si la hay) por una **columna 5-8 px dentro del borde izquierdo**: es blanca de arriba abajo y no lleva texto. Contar
   píxeles blancos por fila falla con fondos claros. Medir **x0, y0, x1, y1** de la caja, su **alto por línea** y el **radio** de las
   esquinas.
3. **Medir lo demás:**
   - color real del relleno (`253` en el original de V30.2, no 235 ni 255) y del texto;
   - **relleno lateral y vertical** de la caja alrededor del texto;
   - **paso de línea** (distancia entre dos líneas) y cuánto crece la caja por línea extra;
   - **centro del bloque** como % de la altura del vídeo (V720: 58,7 %; V735 cuerpo: 70 %; V565 karaoke: 77 %; estándar D: 77,3 %);
   - **contorno** (grosor en px y color) y **sombra** si la hay;
   - **máximo de líneas y ancho máximo** del texto/caja.
4. **Identificar la fuente y calibrar el tamaño.** Se prueban fuentes candidatas (Proxima Nova, Montserrat, Poppins…) sobre **la misma
   frase**. El **tamaño se deduce del ratio de anchos de la misma palabra** en el original y en el render, **no de proporciones teóricas**
   (la cap-height nominal de Proxima Nova, 0,667 em, no se cumple en el fichero y llevó a 88 px cuando lo correcto era 102).
5. **Verificar renderizando LA MISMA FRASE sobre EL MISMO FONDO** y comparando al píxel (caja, texto, rellenos, valor del blanco).
   - **Comparar frases distintas no sirve**: el relleno y el grosor aparente dependen del texto, y se pueden encadenar iteraciones sin
     converger.
   - **No medir sobre un fotograma del original que ya lleva su subtítulo quemado**: se mide la unión de los dos y sale un falso «idéntico»
     (así se anunciaron 105 px cuando el script daba 91). Se renderiza sobre fondo liso.
   - Cuidado con el `crop`: uno que se salga del cuadro se desplaza solo y falsea la Y en ~30 px.
6. **Medir también el comportamiento**, no solo el aspecto: cuántas palabras por cue, cuántas líneas, si el hook tiene estilo propio y
   cuántos cues dura, si hay emoji, si hay huecos entre cues o se mantiene el texto, y **cuándo cambia el original** respecto a la voz y a
   los cortes (se anotan los fotogramas en que cambia el texto, igual que hace `verificar_subs_cortes.py` con el alfa).
7. **Cuando el original va en 720x1280**, se mide en su resolución y se **escala por `K = ancho/720`** a 1080x1920 (así están hechos A y C).
8. **Dónde se anota:** las constantes quedan en la cabecera de la herramienta (como en `subs_original_mov.py`) y la ficha de estilo en
   `conocimiento/formacion/ESTILO-SUBTITULOS.md` solo la cambia Lino (se le propone el texto). Si el estilo es nuevo, se crea una
   herramienta o un modo en `herramientas/video/` con rutas relativas y se anota en `herramientas/INDICE_HERRAMIENTAS.md`.
9. **Se enseña la comparación a Anton** (tira con el original y el render, mismo fotograma) antes de dar el estilo por bueno.

---

## H. Verificación y entrega (para todos)

- [ ] Texto = guion; avisos de alineación leídos; coincide con el audio.
- [ ] Minúsculas (mayúscula tras punto y nombres propios); cifras en números; «biofilm» sin acento.
- [ ] Ningún cue acaba en conector ni parte un bloque indivisible; 3-6 palabras y 1-6 s (excepciones anotadas con motivo).
- [ ] `verificar_subs_cortes.py`: 0 cambios a 1-6 fotogramas de un corte (en A, B, C).
- [ ] `comprobar_segmentacion_srt.py` limpio (en E).
- [ ] Estilo comparado con la referencia (mismo fotograma, mismo fondo) y 4-6 fotogramas compuestos vistos a tamaño real.
- [ ] `.mov` con la duración exacta de la secuencia, 1080x1920, 25 fps, con alfa, en `02_BASE`; importado sin colocar.
- [ ] Coste informado (0 $).

## I. Problemas conocidos

- **`--grupos` no coincide:** palabra de más o de menos frente al guion, o cifra en letra donde el script la pasa a número.
- **Cambio a 1-6 fotogramas de un corte sin estar en él:** se mueve el corte entre cues en `grupos.txt` o se acepta y se anota.
- **Fuente no encontrada:** cajas, `trabajo/_tools/fonts/ProximaNova-Bold.otf` (`--fuente`); karaoke y V735, `Montserrat-*.ttf` de
  `C:\Windows\Fonts`.
- **Los claims no los decide el subtítulo:** si guion y voz difieren en una cifra de eficacia, se avisa, no se elige.
- **El género de quien habla** lo hereda el subtítulo del guion (se comprueba contra la voz).

## J. Ficheros de ejemplo (V741)

`EDITS\V741\_subs\`: `stt.json`, `cortes.json`, `guion_texto.txt`, `grupos.txt` (62 cues), `auto_cues.txt` (borrador), `x_cues.txt` (final),
`x_cortes.txt` (informe de cortes). Entrega: `EDITS\V741\02_BASE\V741_ES_subs_cajas.mov`.
