# Reglas de prompting para Omni (criterio base de la mesa; viaja a todos los editores)

Cómo escribe Claude los prompts de vídeo para Anton. Salen de V565 (24 nov 2026): los 62 prompts salieron muy bien de entrada y con ellos se rehacen/mejoran los siguientes.
**Cada corrección de Anton que sume información sobre cómo mejorar un prompt se AÑADE aquí** (sección «Registro de correcciones», con fecha y toma), además de aplicarse a la toma.
No es una regla de Lino ni del equipo: no tocar `.claude/rules/` ni el `README.md` del repo por esto.

## 1. Estructura del prompt (en español, un solo párrafo de arranque + secciones)

1. **Resumen en prosa** (qué pasa y cómo termina la toma), una sola toma continua, sin cortes.
2. **Referencias**: imagen 1 = fotograma inicial exacto (la toma arranca idéntica); rostro de cada personaje «solo rasgos, piel y pelo»; hoja de personaje «solo ropa y proporciones, sin reproducir paneles ni fondo gris»; «hay exactamente un X en este vídeo y aparece una sola vez en cada fotograma»; máx. 6 refs y ≤ 2 personajes con imagen (el resto se describe con palabras).
3. **Personajes**: aspecto y ropa fijos, «conserva su aspecto, su ropa y su posición durante toda la toma».
4. **Lugar y anclajes**: quién está a izquierda/derecha/fondo; «siempre a la izquierda…, nunca cambian de lado».
5. **Objetos**: UN dueño por objeto y por segmento; qué pasa con él (se apoya, se entrega).
6. **Guion de eventos por segmentos** (0-4 s, 4-9 s…): cada segmento con «Al inicio…», «Evento principal…», «Al final…» (estado final en positivo).
7. **Cámara**, **Emoción**, **Voces**, **Sonido**, **Consistencia**.

## 2. Acting

- Antes de escribir, mirar los fotogramas del original en orden y anotar las ACCIONES FÍSICAS (se levanta, se gira, entrega, camina). Si no están en el prompt, Omni no las hace.
- No suavizar la emoción: nada de «calculado», «contenido», «sin llorar» salvo orden de Anton. Describir señales físicas (voz quebrada, ojos húmedos, cejas con extremo interior arriba), no gestos.
- Dirección vocal POR SEGMENTO (volumen, ritmo, pausas, quiebre). Frases emocionales ≥ 3,5 s.
- Los secundarios llevan mirada y estado fijados en cada segmento (si no, derivan: al celular, a cámara).
- Un solo cambio por segmento; movimiento descrito como contacto (apoya, suelta), no como magia.

## 3. Miradas

- La mirada se declara siempre y por personaje. Por defecto, nadie mira al lente (raccord de miradas).
- Si el original mira al lente (la cámara es el punto de vista de Roxana), se clona: «mira directo al lente, como si el lente fuera Roxana».
- Decisión por toma de Anton en V565: T04, T08, T09 y Ricardo en T20/T26 miran al lente; T02, T03, T05, T06, T07 no.

## 4. Diálogo

- La frase que cruza dos tomas va COMPLETA en ambas, con el mismo ritmo, emoción y dirección vocal, para que Anton corte en montaje sin salto de diálogo. Si la segunda toma «retoma» una frase, empieza en la frase anterior completa (T70 retoma desde «En una cosa tenías razón…»).
- Omni estira el habla para llenar el clip y puede cortarla si no cabe: duración = habla + margen corto, la frase final con deadline («termina COMPLETA antes de X s») y ≥ 1 s de margen.
- Para evitar que ALUCINE audio o guion al final (T21, T42, T70): no dejar más de ~1,5 s de clip tras la última palabra, y escribir «después de la última palabra nadie vuelve a hablar: solo ambiente».
- Ritmo: si sale lento (T68), pedir «ritmo medio-rápido, sin pausas largas» y recortar las pausas entre frases. Si una frase no cabe en 15 s, se parte en un punto lógico o se da plan B.

## 5. Texto, subtítulos y producto

- «Sin subtítulos ni texto en pantalla» va en Sonido Y se repite en el resumen cuando salió con subtítulos (T44).
- La voz no debe cambiar a mitad de toma: describir la voz completa una vez y repetir «la misma voz del primer al último segundo».
- Paquete de Selvia: imagen de referencia del empaque nuevo, cara frontal siempre visible, no girarlo, no taparlo con los dedos, «hay exactamente un paquete». Las tomas con producto se hacen en Flow (T46, T47, T54, T63).

## 5b. Acciones con objeto que Omni no logra (receta validada en T21, 24 nov)

Caso: «dejar una pesa en el portapesas» falló dos veces con solo prompt (v1: la pesa desaparece en el aire; v2: seguía fallando aunque se le dio un hueco concreto). Funcionó a la primera con esto:
1. **No pedirle la acción.** Se cambia el FRAME INICIAL al estado inmediatamente POSTERIOR a la acción: el objeto ya colocado en su sitio y la mano recién soltada (abierta, relajada, junto al objeto, como quien acaba de soltarlo).
2. **Retoque de un solo cambio** sobre el frame aprobado (Nano Banana 2.1, única referencia = ese frame, prompt «Haz exactamente la misma imagen… cambia SOLO una cosa: el objeto ya no está en la mano, está colocado en [sitio concreto] y la mano queda [estado]. Todo lo demás igual»). Sin segunda referencia.
3. **Prompt sin ninguna acción con el objeto**: el objeto «ya está colocado desde el primer fotograma y se queda quieto toda la toma; nadie lo toca ni lo mueve». Las manos «vacías; la que lo soltó, abierta y relajada junto a él». La toma arranca ya en el acting siguiente (mirar a Roxana, hablar, caminar).
4. Se guarda el frame anterior como `T##_anterior_<motivo>.png` por si hay que volver.
Aplicable a cualquier acción de manipular objetos (soltar, colocar, dejar, guardar) que falle: pasar del «hacerlo» al «ya está hecho».

## 5c. Receta 2: HACER la acción con el objeto (T21 c y T21 d, 28 nov 2026: 2 de 2 a la primera)

Anton quiere dominar la interacción con objetos (sube el realismo de toda la producción), así que esta receta sustituye a la 5b salvo que falle. Lo que funcionó:
1. **Frame inicial = estado ANTERIOR a la acción** (la mancuerna ya en la mano, junto al rack: `T21_anterior_pesa.png`), no el posterior.
2. **Micropasos de contacto, en orden y con la mirada:** «baja la mirada a la mancuerna, la baja con la mano hasta el hueco del rack, la apoya (contacto, con un golpe sordo y suave), abre los dedos, retira la mano vacía y levanta la mirada hacia Roxana».
3. **Bloque Objetos:** «UNA mancuerna, es la única que se mueve; las demás no se mueven nunca; se queda en el hueco, siempre visible; no desaparece, no flota y no se duplica».
4. **«Toda la acción dura menos de dos segundos»** y el sonido del contacto dicho en Sonido.
5. La sexta referencia con el estado posterior (T21 d) **empeoró el acting general** («bastante mala», Anton): NO usarla.
Resultado (Anton, viéndolo en la mesa): el MOVIMIENTO de dejar la pesa sale «extremadamente bien» (mejor en T21 c), pero **falla el LUGAR**: la deja encima de las otras mancuernas que ya estaban en el rack, atravesándolas; el hueco libre estaba justo al costado. (Mi zoom a 360p no lo detectó: lo vio Anton.) **Siempre hay que decir DÓNDE está el hueco libre** (en qué lado del plano, junto a qué mancuernas) y prohibir apoyarla encima de otras o atravesarlas.
**RECETA COMPLETA VALIDADA: T21 f = 10/10 (Anton, 28 nov 2026).** Suma a los puntos 1-4: (6) **LUGAR exacto** dicho en el plano (el hueco libre más a la DERECHA DEL PLANO que la última mancuerna de la fila); (7) **ORIENTACIÓN** del objeto en su sitio final («las mancuernas del rack están ACOSTADAS, en horizontal, mango paralelo a la repisa; la suya queda igual, nunca de pie»); (8) **OCLUSIÓN: copiar el recurso del original**: el hueco queda detrás de la actriz vista desde la cámara, la mano y el objeto quedan tapados por su cuerpo, no se ve el instante del contacto (solo el golpe sordo), la mano reaparece vacía y la actriz no se mueve de su sitio. Y el resto del prompt = el de la toma que ya tenía buen acting (T21 b: ritmo medio-lento, miradas naturales, dirección en el plano). **Método:** ante cualquier contacto delicado, MIRAR CÓMO LO RESUELVE EL ORIGINAL (qué lo tapa, desde dónde se ve) y reproducir ese recurso en vez de pedirle a Omni que muestre el contacto.

## 6. Ropa y continuidad

- La ropa se iguala entre frames de una misma escena. Restaurante: Roxana vestido esmeralda sin tirantes; Claudia vestido negro de hombros descubiertos asimétrico con colgante dorado.
- Los personajes que ya no deben estar (un mesero) se dicen explícitamente: «sale del cuadro caminando y no vuelve a aparecer».
- Objetos que Omni hace desaparecer (la pesa en el aire): ponerlos en un soporte concreto, «la apoya en el hueco del rack y queda quieta ahí».

## 7. Moderación

- Omni bloquea cama con hombre sin camiseta (recámara T02, T04, T06, T08, T09, T10). Variante: camiseta blanca de algodón y sin nombres propios; si persiste, frame inicial nuevo con camiseta aprobado por Anton, o Flow.
- **Receta que desbloqueó T02 (24 nov):** camiseta y pijama solos NO bastaron (dos intentos bloqueados, los bloqueados no se cobran). Pasó con el frame de camiseta + pijama gris Y un prompt aligerado: la mujer de la cama pasa a «mujer adulta de unos 35 años» (no 25), sin nombres propios («la vecina») y «en el cuarto» en vez de «en la cama»; se mantiene el resto. Hipótesis: lo que dispara el filtro es el conjunto hombre mayor + mujer joven en la cama. No sé qué cambio fue el decisivo: para T04, T06, T08, T09, T10 aplicar los tres a la vez.
- **Con el frame original de torso descubierto, ningún prompt pasa (T02, 24 nov):** el prompt aligerado (adulta de 35, sin nombres, «en el cuarto») con el frame aprobado sin camiseta se bloqueó dos veces, incluso quitando del texto toda mención al torso y al camisón. El disparador es la IMAGEN (torso desnudo en la cama), no el texto. Con frame de camiseta + prompt aligerado, sí pasa. Para mantener el torso descubierto: Flow, no la API.
- Si falla por moderación no es culpa del prompt: se avisa y se resuelve al final, no bloquea el resto.

## 8. Operativa

- Prompt se aprueba en la mesa ANTES de generar; una tirada por toma. Sin topes de gasto ni de peticiones (decisión de Anton, 25 nov 2026): la cabecera de la mesa solo informa del gasto total. Ver `FLUJO_MESA.md`.
- Claude genera a mano con `generar_tomas.py`; no hay lanzador automático. 360p con Omni, luego Nomos a 1080 de los aprobados (no se regenera a 720).
- Una toma está «terminada» solo cuando: prompt aprobado → clip generado → clip aprobado → escalada. La mesa muestra la etapa en cada tarjeta.

## 9. NORMA para planos complejos o bloqueados: Seedance 2.5 Pro (Magnific) + voice changer (Anton, 25 nov 2026)

Cuando una toma es compleja (varios personajes, contacto, ropa/torso descubierto) o Omni la bloquea por moderación, **no se pelea con Omni ni se hace un swap de personajes sobre vídeo**: se genera la toma directa con **Seedance 2.5 Pro por Magnific** usando el frame APROBADO ORIGINAL y se pasa la voz por el voice changer de ElevenLabs. Anton: «es mucho más sencillo que el swap de personajes».
Cómo se hizo (T04, V565):
1. **Referencias (en este orden, citadas @Image1..N):** @Image1 = el frame aprobado ORIGINAL (p. ej. `T04_anterior_torso.png`, sin camiseta; se recupera de `_mesa_local/media/res/swap_A_T##_v*.png` si falta), @Image2-3 = rostro + hoja de Gerardo, @Image4-5 = rostro + hoja de Daniela. «La toma arranca idéntica a @Image1, con el aspecto y la ropa de los dos tal como están».
2. **Prompt:** el mismo del acting (escena, miradas, tiempos por tramos, frases entre comillas, voces con «Mexican Spanish accent», «cada voz es siempre la misma», sin subtítulos, sin música), con la ropa descrita tal cual el frame (sin camiseta, camisón negro) y la acción original (ella sube el edredón al pecho). Seedance acepta el frame sin camiseta; Omni no.
3. **Ajustes:** 720p (≈ $0,55/s estimado; 1080p medido ≈ $0,97/s), 9 s para T04, una tirada. Herramienta: `generar_seedance.py <V_T##> --res 720p --duracion N --prompt-archivo ... --refs ...` (Python; **node no está instalado**; la clave MAGNIFIC_API_KEY se lee de la variable de usuario de Windows). Registra el resultado en la tarjeta (via `seedance`) con las palabras detectadas.
4. **QC:** `palabras_toma.py` para las palabras y tiempos. En T04 salieron todas y correctas; Seedance NO respeta los tiempos exactos (la pregunta entró a 3,9 s en vez de 2,3 s, con pausas de 1,7-3,4 s): se recorta en montaje.
5. **Voz:** la voz de Seedance se usa como base y se pasa por el voice changer de ElevenLabs (cuenta de Anton) con una referencia de 15 s de Gerardo (`AUDIO_VOZ/gerardo_ref_15s.wav`, hecha con `unir_trozos.py` a partir de varios clips). Anton: «la voz está bien lograda».
6. **Escalado:** 720p -> 1080 con el flujo Nomos al aprobar (automático con ComfyUI abierto).
7. **Botón «Pedir a Claude»** en cada tarjeta de vídeo (Seedance u Omni): deja el pedido; Anton dice «genera los pedidos»; `pedidos.py` los lista.
Coste real no medible (la API no lo devuelve): estimar y avisar antes.

## 10. Entender antes de escribir (V569, 1 dic 2026)

- **La historia se lee antes que los fotogramas.** Un beso insistente no es tierno y un «estoy cansada» puede ser un rechazo: sin el contexto, el fotograma engaña.
- **Dos visores + director:** Claude (mapa de acciones) y el modelo de Google (`visor_gemini.py`, ciego y con contexto) leen la toma; las discrepancias van como `preguntas` al director. Si ciego y contexto difieren, el contexto está sesgando o la toma es ambigua: se pregunta.
- **La coreografía de cámara se pregunta al visor** (`--pregunta`) antes de escribir; no se supone. En T04 de V569 el spec decía «pomo a la derecha, mano derecha» y era al revés.
- **El prompt solo se escribe cuando el director pulsa «Generar prompt»** y es el `prompt_final` editable: lo que ve el director es exactamente lo que se envía.

- **Tomas de diálogo (V569, 2 dic 2026):** si una toma pierde frases, quita los tramos mudos y haz que hable mientras se mueve; si la frase la dice el personaje equivocado, fija en «Voces» quién habla primero y que el otro no habla hasta su segundo; si un objeto de la escena desaparece, declara que es visible en todos los fotogramas y no lo tapes ni acerques tanto el zoom que salga de cuadro.

## Registro de correcciones (añadir aquí cada aprendizaje)

- 24 nov 2026 · T67 v1: Gerardo no se levanta, no suena arrepentido, la amante vuelve al celular → acciones físicas, voz por segmento, no suavizar emoción, fijar mirada de secundarios.
- 24 nov · T21: la pesa desaparece en el aire y alucina audio al final → soporte concreto para el objeto; duración ajustada y cierre de audio explícito.
- 24 nov · T21 v2: sigue fallando dejar la pesa (Anton) → una acción con objeto que Omni no sabe hacer NO se reintenta con más texto: se cambia el frame inicial al estado POSTERIOR a la acción (pesa ya en el portapesas, mano recién soltada) y el acting arranca desde ahí.
- 24 nov · T21 v3: pausa entre «hay que arreglar lo que está pasando» y «dentro de tu cuerpo» → una frase que cruza el límite de dos segmentos de tiempo mete una pausa. Una frase continua va dentro de UN solo segmento («de un solo tirón, sin pausa ni respiración»); el cambio de tono se pide dentro de la misma frase, sin cortar el ritmo.
- 24 nov · T35: no se ve la hinchazón final → describir el estado final visible de la barriga como evento y dar tiempo al plano.
- 24 nov · T42: alucina el guion al final (acting bien) → cierre de audio explícito y menos margen tras la última palabra.
- 24 nov · T44: salen subtítulos y la voz cambia → «sin subtítulos» también en el resumen; voz fija de principio a fin.
- 24 nov · T64: el mesero se queda parado detrás → debe irse de escena; decirlo.
- 24 nov · T68: va muy lento → ritmo medio-rápido.
- 26 nov · V648 A (lee un comentario en el móvil): v1 miraba a cámara en vez de leer (el acting que pedía el cliente era leer el móvil); v2 leyó bien pero Omni CAMBIÓ la cocina y el encuadre. Receta que funcionó (v3): (1) pedir la mirada en la pantalla «durante toda la toma, nunca al lente» y que la toma arranca idéntica con la cabeza inclinada; (2) bloque «Lugar y anclajes (idénticos a la imagen 1, no se cambian ni se reencuadran)» que NOMBRA lo que se ve en el frame (nevera de acero al borde izquierdo, estantes de madera a la derecha, tres lámparas, encimera con tiradores dorados, de la cabeza a las rodillas) y «misma distancia y mismo encuadre»; sin ese bloque Omni inventa otro decorado.
- 24 nov · T70: el diálogo del final estaba mal → la toma retoma desde «En una cosa tenías razón…» (f75 + f76 + f77 + f78).
- 28 nov · T21 b (primera toma con el flujo nuevo: mapa de acciones -> checklist_toma.py -> línea de tiempo -> prompt): **izquierda y derecha SIEMPRE son las del PLANO** (izquierda = borde izquierdo de la imagen, píxel 0 del eje x; derecha = píxel 1080), nunca las de los personajes; en el prompt se escribe «hacia la izquierda del cuadro» y se dice una vez que lo son. Caminan hacia la izquierda del plano.
- 28 nov · T21 b: **la mirada de los secundarios es natural, no fija en la persona**: mira al frente, a los objetos y a las acciones (la pesa, las manos, el camino), con algún vistazo breve al otro; sostener la mirada fija en el otro no es natural (Anton). Vale también para quien habla: mira al otro a ratos.
- 28 nov · T21 b: **se conservan las pausas del original** (la de ~0,7 s tras «una sola pesa,»): en el prompt, pausa corta explícita; la parte siguiente sigue siendo una sola frase continua sin pausa. El sistema local ya las marca en la línea de tiempo.
- 17 dic 2026 · V2 Cayenne T26_VO: Omni pronuncia mal las siglas («TRPV1» salió como «TRV1» borroso, sin la P, en 0,72 s). Receta: en la frase entre comillas se escribe el **deletreo en español** («te erre pe ve uno») y se añade un bloque «PRONUNCIATION: … letter by letter as the Spanish letter names, with a tiny pause between letters, never as one word, never in English». El QC/stt espera el deletreo; si la toma deletrea bien, ElevenLabs Scribe devuelve la sigla entera por spell-back («TRPV1», 0,96 s) — esa duración mayor y la sigla completa son la señal de que deletreó. Pendiente del oído de Anton.
- 28 nov · T21 b: cuando se prueba un flujo nuevo, **no se corrige con el prompt anterior**: se juzga el resultado del flujo nuevo (el anterior es un 6; el nuevo tiene que ser un 7 para ser mejor).
- 28 nov · T21 b v1 (resultado): con 10 s pedidos, la frase de 20 palabras salió COMPLETA en 5,9 s (de 0,48 a 6,34 s, ritmo más rápido que el «medio-lento» pedido) y quedaron 3,7 s de cola caminando sin hablar: **Omni no siempre estira el habla para llenar el clip**; duración = tiempo real de la frase (~6 s para esas 20 palabras + la pausa) + ≤ 1,5 s, o sea unos 8 s. La pausa pedida de «medio segundo» salió de 1,04 s: para una pausa corta, pedir «una pausa breve, casi imperceptible». Las acciones ancladas a palabras (gesto y echar a andar «cuando dice hay que arreglar») ocurrieron justo en la palabra (3,08 s). Omni ensanchó el encuadre respecto al frame inicial (se ve el cuerpo entero al caminar): si importa el encuadre, repetirlo más veces o fijarlo con medidas.
- 28 nov · T21 b, VALORACIÓN DE ANTON: **7/10** («vamos por buen camino»; el prompt anterior de T21 era un 6). Lo que está bien y se conserva: el **ritmo «medio»** (ni rápido ni lento), el **encuadre** (le parece muy bueno aunque sea más ancho que el frame inicial) y la **estructura del flujo**. Correcciones a lo que yo había anotado: la **cola muerta NO es problema** (se corta en montaje), no hace falta ajustar la duración a la frase; el ensanchado del encuadre tampoco. Lo que falta: (1) **dominar la interacción con objetos** (la pesa): Anton quiere que Omni HAGA la acción, no esquivarla con el frame posterior (5b) porque dominarla sube el realismo de toda la producción; (2) **la pausa pedida debe cumplirse**: si el prompt la pide, tiene que salir (pedí medio segundo, salió 1,04 s; original 0,7 s). T21 c y T21 d (pendientes) prueban las dos cosas.
- 28 nov · **CORRECCIÓN DE MEDIDA (mía):** la pausa real del original de T21 entre «weight,» y «we» es de **≈0,35 s** (fin de palabra a inicio de la siguiente; Whisper 0,32 s, ElevenLabs 0,36 s). Los «0,7 s» que se citaron eran de INICIO a inicio de palabra (incluyen lo que dura la propia palabra). **Las pausas se miden siempre de fin de palabra a inicio de la siguiente.** Por eso T21 b (pausa pedida 0,5 s, salió 1,04 s) quedó 3 veces más larga que la del original, y T21 c/d se corrigieron a ≈0,3 s.
- 28 nov · T21 c y d (RESULTADO): **la pesa funcionó en las dos** (receta 5c). **La pausa NO se cumplió en ninguna:** pedida de 0,3 s en segundos (c) y fijada con tiempos 2,0 -> 2,3 s (d) salieron de **1,44 y 1,38 s** (T21 b: pedida 0,5 s, salió 1,04 s). Cuanto más se menciona la pausa, más larga sale; además la primera parte se estira cuando lleva la acción (de 1,6 s a 2,3 s) y aparecen micropausas de 0,42-0,56 s dentro de la primera frase. Los anclajes a palabras se desajustan cuando la acción previa dura más: en T21 b echó a andar en «hay» (3,08 s); en c y d echó a andar ~1,3 s antes de «hay». Con n=1 por variante no se separa el efecto del azar: falta una calibración de la pausa (sin acción y con repeticiones).
- 28 nov · T21 b / c / d, VALORACIÓN DE ANTON: **b es la mejor en acting general** (caminan al lugar correcto, pausas correctas, más naturalidad); c actúa bien pero mucho peor que b; **d es bastante mala en general**; la mejor dejando la pesa es **c**. Falla en todas el lugar donde deja la pesa (la deja sobre otras; el hueco está al costado). **Para Anton las pausas de b eran «correctas»** (1,04 s en la coma, sin micropausas): el criterio no es 0,35 s sino «pausa solo en la coma, sin micropausas dentro de las frases y de duración natural»; en c y d fallaron por las micropausas de 0,42-0,56 s y los 1,4 s. Hipótesis (sin separar del azar, n=1): la acción de la pesa al principio estira la primera frase y desajusta los anclajes de la marcha; repetir b una vez más mediría la variación entre tiradas.
- 28 nov · T21: **el hueco libre del rack está más a la DERECHA DEL PLANO que la última mancuerna de la fila** (Anton). En el prompt: decir en qué lado del plano está y junto a qué, que la lleva en línea recta a la altura de la repisa SIN tocar otras, y que NUNCA la apoya encima de otras mancuernas ni las atraviesa (T21 e).
- 28 nov · **REGRESIÓN MÍA al pasar de T21 b a T21 c/d (corregida en T21 e):** sin querer cambié «ritmo medio-lento» (el de b, que a Anton le gustó) por «medio», reescribí 6 párrafos más y alargué el prompt (5.848 -> 6.881 caracteres). Al probar una variante, **cambiar solo lo que se quiere probar** y comprobar con un diff párrafo a párrafo contra el prompt que funcionó. T21 b2 = repetición exacta de b para medir la variación entre tiradas.
- 28 nov · T21 b2 y e, MEDIDO EN EL AUDIO (silencio de fin de «pesa,» a inicio de «hay»): **b 1,04 s, b2 0,96 s** (mismo prompt: la pausa es reproducible, ±0,05 s) frente a **c 1,44, d 1,38, e 1,64 s** (los tres llevan la acción de la pesa en la primera frase). La primera parte también se estira con la acción: 1,6 s en b, 2,2 en b2, 2,3 en c, 2,4 en e, con micropausas de 0,42-0,58 s. Hipótesis fuerte (3 con acción contra 2 sin ella): **la acción con objeto durante la primera frase alarga la pausa de la coma en +0,4-0,7 s y mete micropausas**. b2 repitió la estructura de b (andan hacia la izquierda del plano, Roxana mira a la pesa y luego al frente, gesto de mano abierta), con variación en el fondo del gimnasio (pared amarilla) y en el tiempo de la primera frase. Opción pendiente: separar la acción de la pesa en una toma corta propia y montarla con una toma tipo b para la conversación.
- 28 nov · T21 b2 / e, VALORACIÓN DE ANTON: **b2 = 8+ en acting**; **e = 7+** («bastante bueno»): ubica bien la pesa en el lugar, pero **la intenta dejar PARADA** en vez de acostada como van las del rack, y luego **«desaparece»**. **RECURSO 1, ORIENTACIÓN:** decir que las mancuernas del rack están ACOSTADAS (horizontales, mango paralelo a la repisa) y que la suya queda igual, nunca de pie ni vertical. **RECURSO 2, OCLUSIÓN:** en el original la pesa se deja DETRÁS de la actriz, que tapa el instante exacto del apoyo; «podemos usar esos recursos: tapar esos errores con la actriz o con otras cosas para evitar que se vea desaparecer una mancuerna en el aire, dando la sensación de que sí la deja». En el prompt: el hueco queda detrás de Roxana vista desde la cámara, la mano y la mancuerna quedan tapadas por su cuerpo, la mano reaparece vacía, y Roxana no se mueve de su sitio (T21 f). Si Omni sigue fallando un contacto, taparlo con otro elemento (borde del cuadro, la propia mano, un movimiento de cámara) en lugar de pedirle que lo muestre.
- 28 nov · **Lección para el sistema local:** el sistema marcó varias veces «la mano toca el cuerpo de la mujer» (0,5-1,0 s) y el 8B dijo «hombro» o «cadera»; yo lo traté como alucinación y era probablemente la OCLUSIÓN del original (la mano detrás de ella). Un falso positivo repetido de «toca a la otra persona» o «mano sobre el cuerpo de X» puede ser un recurso de ocultación. Todo checklist de una toma con un objeto o gesto delicado debe incluir: «¿la mano o el objeto queda tapado, total o parcialmente, por otro personaje u objeto en algún momento?».
- 28 nov · **T21 f = 10/10 (Anton)**, tras b 7, b2 8+, c/d peores, e 7+. Lo que lo logró: la receta completa de §5c (frame anterior + micropasos + lugar en el plano + acostada + OCLUSIÓN tras la actriz) sobre el texto de b. Medido en el audio: frase completa (de 0,58 a 8,68 s, antes del límite de 9 s), pausa en la coma 1,02 s y micropausas de 0,4-1,1 s dentro de la primera frase; Anton lo da por bueno. Hay que recordar que las dos claves (acostada y ocultarlo con la actriz) las vio ANTON mirando el original y el clip generado, no el sistema local: el método funciona como conversación entre el sistema (tiempos, medidas), Claude (prompt, medida del audio) y Anton (ojo sobre el original y los clips).
