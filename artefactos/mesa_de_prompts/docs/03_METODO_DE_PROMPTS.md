# 03 · El método: cómo se obtienen prompts tan profundos

Este documento es el centro de la guía. La idea es simple: **un buen prompt de vídeo no se encuentra probando, se construye entendiendo primero lo que pasa en el original**.
El prompt resultante es largo (5.000-7.500 caracteres), concreto y **comprobable**: cada frase se puede verificar contra el clip generado.

Ejemplo real de 10/10: `ejemplos/T21f_prompt.txt`. Historia completa de cómo se llegó: `07_CASO_T21.md`.

## 1. Las seis capas

**Capa A · Mapa de acciones.** `mapa_acciones.py T##` saca de un corte una sola imagen (cuadrícula de 6 × 3) con un fotograma cada 0,5 s y su segundo. Una imagen cuesta mucho
menos que decenas de fotogramas sueltos y no hay saltos grandes entre ellos. Para una acción rápida, zoom: `--ini 2 --fin 5 --paso 0.2`. Claude lo mira y hace su análisis
primero, antes de usar ninguna máquina. (Ejemplo: `ejemplos/T21_mapa_acciones.jpg`.)

**Capa B · Checklist por toma.** Con lo que ve en el mapa, Claude escribe un fichero corto `CLIPS/mapa/T##.checklist.json`:
- **personajes** (cómo se les describe),
- **regiones** (fracciones del cuadro donde mirar de cerca, con una ventana de tiempo opcional: la zona de las manos y el objeto),
- **preguntas SI/NO**, cada una con **tres formulaciones** (una de ellas invertida) y el tipo: `cambio_unico` (un estado que cambia una vez: «¿tiene la pesa en la mano?») o `serie`
  (SI/NO a lo largo del tiempo).
Son pocos tokens para Claude y concentran el análisis donde importa. (Ejemplo: `ejemplos/T21.checklist.json`.)

**Capa C · Sistema local de análisis.** `checklist_toma.py T##` responde el checklist en **todos los fotogramas** (cada 0,25 s) con modelos de visión que corren en la PC, sin coste:
- **Qwen3-VL 32B** (llama.cpp, imagen primero para cachear el prefill) y, como **segunda opinión**, **Qwen3-VL 8B**.
- **Recortes a resolución nativa** de la región señalada: el modelo no localiza bien una mano por sí solo, así que Claude le dice dónde mirar.
- **Código, no modelo**, para lo que se puede medir: ajuste de **un único cambio de estado** con intervalo de incertidumbre; **energía de movimiento** de la región; **cámara** por flujo
  óptico (OpenCV: fija / se mueve, hacia qué lado del plano, cuánto); **audio** con **dos transcripciones** (Whisper local y ElevenLabs) y sus diferencias; **pausas** entre palabras;
  **quién habla**.
- La **incertidumbre** se calcula por código: formulaciones que discrepan, el 8B que contradice al 32B, estados que aparecen en un solo fotograma, cámara poco fiable.
- Solo los **intervalos inciertos** generan una **tira densa** de fotogramas (cada 0,125-0,2 s) para que Claude los mire.
Salida: `CLIPS/mapa/T##.timeline.txt` (+ `.json`). Para T21: 158 s en una 3090. (Ejemplo: `ejemplos/T21.timeline.txt`.)

> **Esta capa es un banco de pruebas local y es sustituible.** Qwen3-VL (llama.cpp) y Whisper corren en la PC de Anton para probar y mejorar el flujo; no son un requisito del método. En otras PC se puede usar **Ollama con su API**, otro servidor local con API compatible con OpenAI (vLLM, LM Studio…) o un **proveedor de API en la nube que sirva Qwen3-VL**. Hoy los scripts solo hablan con `llama-server`; usar otro proveedor requiere un modo `--api-url` que **aún no existe y no se ha probado**. Lo que cualquier proveedor debe ofrecer: imagen en el chat y respuestas SI/NO rápidas (y, si se quiere la probabilidad, `logprobs`; sin ellos se puede aproximar votando varias respuestas). Antes de usar la nube hay que pensar en el coste por toma (cientos de llamadas con imagen), la privacidad (se enviarían fotogramas de anuncios originales y de nuestros personajes) y la moderación del proveedor.

**Capa D · Prompt con estructura fija.** Claude contrasta su análisis con la línea de tiempo, mira las tiras de las dudas, **pregunta a Anton lo que no cuadre** y escribe el prompt
(ver §3).

**Capa E · Recetas de Omni.** Lo que ya sabemos que funciona y que falla (ver §5): objetos, oclusión, miradas, diálogo y pausas, moderación, planos complejos.

**Capa F · Bucle de iteración con medidas y ojo.** Se genera, se **mide** el clip (palabras y pausas con `palabras_toma.py`, mapa y zoom) y Anton lo ve al lado del original. Cada corrección
sube un peldaño. Regla: **una variable cada vez**, con un diff párrafo a párrafo contra el prompt que funcionó.

## 2. Qué aporta cada actor

- **El sistema local** aporta *cuándo* y *cuánto*: instantes con intervalo, movimiento, cámara, audio, quién habla, y una lista honesta de dudas. No inventa nada que no mida.
- **Claude** aporta *qué escribir*: la traducción a acciones físicas, la estructura, las reglas de Omni, la medida del audio y el contraste entre fuentes.
- **Anton** aporta *el ojo*: cómo resuelve el original lo delicado, y si el clip generado se ve real. En T21, las dos claves finales (la mancuerna acostada y taparla con la actriz)
  las vio Anton; el sistema no las habría dado solo.

## 3. La estructura del prompt (en español, secciones fijas)

1. **Resumen en prosa**: qué pasa y cómo termina, una sola toma continua, sin cortes, con la duración dentro («Una sola toma continua de 10 segundos…»).
2. **Duración y cierre de audio**: «la frase empieza en el segundo 0 y termina COMPLETA antes de X s; después nadie vuelve a hablar: solo ambiente».
3. **Referencias**: la imagen 1 es el fotograma inicial exacto (la toma arranca idéntica); el rostro de cada personaje «solo rasgos, piel y pelo»; la hoja «solo ropa y proporciones, sin
   paneles ni fondo gris»; «hay exactamente un X y aparece una sola vez en cada fotograma». Máximo 6 referencias y 2 personajes con imagen.
4. **Personajes**: aspecto y ropa fijos, «conservan su aspecto, su ropa y su posición durante toda la toma».
5. **Lugar y anclajes**: quién está a la izquierda/derecha **del cuadro**, qué se ve al fondo, el plano; «nunca cambian de lado».
6. **Objetos**: un dueño por objeto y por segmento; dónde está, cómo está colocado (orientación), qué pasa con él.
7. **Guion de eventos**: las acciones ocurren **mientras habla** y se **anclan a las palabras** («Mientras dice X…», «Cuando dice Y…»), con estado final en positivo.
8. **Miradas** (por personaje; nadie mira al lente; ninguna mirada fija en el otro), **Cámara**, **Emoción** (sin suavizarla), **Voces** (la voz completa una vez, «la misma voz del primer al último
   segundo», ritmo), **Sonido** (sin música, sin subtítulos), **Consistencia**.

## 4. Reglas de oro (cada una nació de un fallo real)

- **Izquierda y derecha son las del plano** (borde izquierdo = píxel 0), nunca las del personaje.
- **Mirada natural**: al frente, a los objetos y a las acciones, con algún vistazo breve al otro; sostener la mirada fija en una persona no es natural.
- **Pausas** medidas de fin de palabra a inicio de la siguiente. Una frase continua va **dentro de un solo segmento**: si cruza el límite de dos segmentos de tiempo, mete una pausa.
- **Actuar mientras se habla**: el diálogo empieza en el segundo 0 y toda la acción ocurre mientras se dice.
- **No suavizar la emoción** («calculado», «contenido»…): describir señales físicas.
- **Los secundarios llevan mirada y estado fijados** en cada tramo, o derivan (al móvil, a cámara).
- **Una acción con objeto = contacto**: apoya, suelta, nunca «magia».
- **Cuando se prueba una variante, cambiar solo eso**, y comprobarlo con un diff.

## 5. Recetas validadas

**Interacción con objetos (receta completa, T21 f = 10/10).** Para que Omni *haga* una acción como «dejar una mancuerna en el rack»:
1. **Frame inicial = estado anterior** a la acción (el objeto ya en la mano, junto al sitio).
2. **Micropasos de contacto en orden y con la mirada**: baja la mirada al objeto, lo baja al hueco, lo apoya (golpe sordo), abre los dedos, retira la mano vacía, levanta la mirada.
3. **Objeto único que se mueve**: «las demás no se mueven nunca; no desaparece, no flota, no se duplica»; «toda la acción dura menos de dos segundos».
4. **Lugar exacto en el plano**: «el hueco libre está más a la DERECHA DEL PLANO que la última mancuerna».
5. **Orientación final**: «las mancuernas del rack están ACOSTADAS, mango paralelo a la repisa; la suya queda igual, nunca de pie» (si no, Omni la deja de pie y «desaparece»).
6. **Oclusión**: copiar el recurso del original. En T21 la pesa se deja **detrás de la actriz**; en el prompt, el hueco queda detrás de ella vista desde la cámara, la mano y el objeto quedan
   tapados por su cuerpo, no se ve el instante del contacto (solo el golpe sordo), la mano reaparece vacía y la actriz no se mueve de su sitio.
   **Método general: ante un contacto delicado, mirar cómo lo resuelve el original y reproducir ese recurso, en vez de pedirle a Omni que lo muestre.**
7. No usar una sexta referencia con el estado posterior: empeoró todo el acting.

**Receta antigua (5b)**: cuando una acción con objeto falla del todo, cambiar el frame inicial al estado **posterior** y no pedir la acción. Sigue siendo el plan B.

**Planos complejos o bloqueados por moderación**: Seedance 2.5 Pro por Magnific con el frame aprobado original y las referencias, y voice changer de ElevenLabs. Más sencillo que un swap
de personajes sobre vídeo.

**Moderación de Omni**: bloquea cama con hombre sin camiseta. La imagen es el disparador (no el texto): con frame de camiseta y prompt aligerado (mujer adulta de 35, sin nombres propios,
«en el cuarto») pasa; para torso descubierto, Seedance o Flow.

**Frases compartidas entre tomas**: la frase que cruza dos tomas va completa en ambas, con el mismo ritmo, para que se corte en montaje sin salto.

## 6. Lo que el sistema local hace bien y lo que no (medido en T21)

Bien: instantes de cambio de estado con intervalo (soltar la pesa a 1,1 s, entre 0,75 y 1,5), mano quieta frente a mano en movimiento (energía de la región), gesto, cámara fija o en
movimiento, quién habla (con el audio), dos transcripciones coincidentes, dirección de la cámara en términos del plano.

Mal o con cuidado:
- La **confianza del modelo no avisa de sus errores**: lee con confianza 1,00 «la mano toca a la mujer» cuando está detrás de ella.
- **Manos y objetos junto a objetos parecidos** (una mancuerna delante de un rack de mancuernas): confusiones sistemáticas. Los falsos positivos repetidos pueden ser **oclusión**: preguntarlo siempre.
- La **boca abierta** no cubre toda la frase; «anda» falla. Quién habla se decide con el audio.
- Describir en abierto alucina; **preguntar cerrado** es unas 10 veces más rápido y más fiable.
- Medida de cámara poco fiable cuando la imagen cambia mucho (tramos marcados como «poco fiable»).

Reglas técnicas aprendidas: **no forzar `-ngl 99`** con el 32B en 24 GB (llena la VRAM, Windows vuelca a memoria compartida y el prefill cae 8 veces); **imagen primero** en el mensaje para
reutilizar el prefill; caché en 8 bits y contexto de 8-16 K bastan.

## 7. Cómo se revisa un clip generado

1. `palabras_toma.py`: ¿frase completa?, ¿dentro del límite?, ¿pausa en la coma?, ¿micropausas?
2. `mapa_acciones.py T## --clip …` y zoom a la zona delicada (a 360p el atravesado de objetos se escapa: lo ve Anton).
3. ¿Se cumplen los anclajes a palabras? (la marcha empieza donde decía el prompt)
4. Anton: acting, mirada, voz, contacto con objetos, naturalidad.
5. Anotar el aprendizaje en el registro de correcciones.

## 8. Cómo se guarda lo aprendido

Cada corrección de Anton que sume información sobre cómo mejorar un prompt se añade al **Registro de correcciones** de `REGLAS_PROMPT_OMNI.md` con fecha y toma, además de aplicarse
a la toma. Las reglas generales se resumen en `06_REGLAS_CLAVE.md` y se copian completas en `anexo_reglas/`.

## 9. Guía: qué mirar en un original (el ojo del director)

Las dos claves que llevaron T21 al 10/10 salieron de mirar bien el original, no del sistema. Esta lista convierte ese ojo en una checklist para cualquiera. Para cada toma con un gesto o un objeto delicado, mirar:

1. **¿Qué tapa a qué?** Un personaje u objeto que oculta una mano o un contacto (oclusión). Si el original lo esconde, el prompt lo copia; no se le pide a Omni que lo muestre.
2. **¿Cómo está colocado el objeto al final?** Orientación (acostada, de pie, boca arriba) y sitio exacto, dicho en el plano.
3. **¿Hacia dónde ocurre cada movimiento?** Siempre en términos del plano (izquierda = borde izquierdo). Quién va delante, quién detrás.
4. **¿La cámara se mueve?** Cuándo empieza, hacia qué lado del plano y si los personajes mantienen su sitio en el cuadro (entonces caminan con ella).
5. **¿Hacia dónde mira cada personaje y cuándo cambia?** Objetos, acciones, el otro, el frente. Las miradas fijas en una persona suelen ser poco naturales.
6. **¿Cómo suena el habla?** Palabras con sus tiempos, ritmo, y pausas medidas de fin de palabra a inicio de la siguiente. ¿Qué pasa mientras se dice cada parte de la frase?
7. **¿Cuándo empieza cada acción respecto a las palabras?** Para anclar los eventos a las palabras del prompt.
8. **¿Qué cambia entre el primer y el último fotograma?** Posiciones, objetos en la mano, ropa, fondo.
9. **¿Hay sonidos de contacto?** Un golpe sordo, pasos: se piden en Sonido.
10. **¿Hay cortes falsos?** Un zoom o un movimiento fuerte que parece un corte y no lo es.

Si algo no queda claro con el mapa y la línea de tiempo, **se pregunta al director** antes de escribir el prompt.
