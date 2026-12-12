# Mejoras de la mesa a partir de V611 (primer día de uso, 4 dic 2026)

Fuentes: registro de uso de V611 (`_mesa_local/uso/INFORME_USO.md`: 4.175 eventos, 6 sesiones, 8 h de reloj y 1 h 38 min de actividad estimada), las 5 notas de la mesa (F8), los 96 mensajes de Anton en el chat de V611 y las memorias que escribió ese chat. **Es una lista de trabajo: nada de esto está implementado ni commiteado.** Mañana, cuando Anton termine V611, se añade lo que falte, se decide y se implementa. Se actualiza este fichero, no se crea otro.

## Lo que funcionó (no tocar)
- Intenciones aprobadas en bloque (37 de una vez), «Modo revisión» de vídeo y «Preparación por escena» se usaron.
- Compuertas saltadas: 0. Errores de la mesa: 1 (`/api/state`, el servidor se reinició) y 1 lentitud (`/api/mapa-imagen`, 26 s).
- Interpolación inicio+final por API: **10/10** en T14 (nota de Claude y de Anton). Hay que meterla en la mesa.

## A. Fallos y fricción confirmados (notas de Anton)
1. **UI incómoda en pantalla dividida (1080 de ancho con el chat al lado): mucho scroll.** Propuesta: diseño compacto para ~960 px; cabecera fija con Aprobar / Pedir cambios siempre visibles; secciones plegadas por defecto (prompt exacto, historial, intentos, aditivos); imagen y prompt en una sola vista sin bajar. Probarlo con la ventana a 960 px.
2. **Al sembrar, la tarjeta sale como «Manual (Flow)» pero luego se lanza por Omni** (nota 10:25 y mensaje 39). Hoy las 170 tarjetas de swap tienen `manual: false`, así que la causa hay que reproducirla. Propuesta: la pastilla se deriva de `ruta` / `motor_manual` / `destino_elegido`, nunca del campo `manual` escrito por un sembrador; los sembradores escriben `manual: false` explícito; prueba que lo verifique.
3. **Los números de las fases deben seguir el orden real del proyecto** (nota 14:01, cortada por el límite de 280 caracteres; mensaje 61: «¿por qué la fase de paquete es 5b y no 5? ¿qué es la 7?»). A veces el paquete es personalizado por iluminación y a veces no; a veces va primero el swap y luego el paquete. Propuesta: `fases.json` se genera por proyecto desde la cadena real (decidida al empezar), se renumera solo, se ocultan las fases vacías (la 7 B-roll) y las compuertas leen ese orden.
4. **El piloto de T01 no cargó los frames iniciales ni las referencias** (nota 14:13). Hoy la tarjeta tiene sus 3 refs, así que se corrigió en el chat, pero la mesa no lo impidió. Propuesta: antes de lanzar, `generar_tomas.py` muestra el «paquete de envío» (prompt + lista ordenada de imágenes con tamaño y coste) y la tarjeta lo enseña en «Qué se enviará»; aborta si el frame inicial no es la ref 1, si falta un fichero, si hay más de 6 refs o el prompt está vacío.
5. **La nota de uso se corta a 280 caracteres** (se perdió el final de la nota sobre fases). Subir a 1.000.
6. **Error silencioso si el servidor se reinicia** (`/api/state` estado 0). La página debe avisar «Mesa desconectada, reintentando» y recuperarse sola.
7. **«Mapa de planos» tarda 26 s en la fase de paquete.** Generarlo en segundo plano con aviso.

## B. Flujo: lo que Anton hizo a mano o corrigió en el chat
8. **Faltó la influencer como personaje** (mensaje 12): el guion la llama CREADORA y estaba en el reparto. Propuesta: `sembrar_reparto (por crear)` lee el apartado PERSONAJES del guion y los personajes de `arco_gemini`, y siembra retrato, hoja y voz de todos; compuerta «reparto completo».
9. **Escenarios genéricos: se usan los del original por swap y no se aprueba nada** (mensaje 13). Las 8 tarjetas de escenario se sembraron igual y se visitó la fase para nada. Propuesta: al empezar, por escena, «fondo del original» o «escenario nuevo»; con «del original» no se siembra tarjeta y la compuerta de escenario no aplica.
10. **Detectar el paquete de la competencia automáticamente** (mensajes 41 y 50: «marca todas las tomas con el paquete de la competencia; si hay mínima duda, a la fase de paquete»). Es la fase más cara: 43 piezas de paquete, 26 min activos, 47 prompts aprobados, 30 retoques, 14 pedidos de cambio. Propuesta: en la lectura única, Gemini marca por toma `producto_competencia: sí | duda | no` y se siembra la fase de paquete con las sí y las duda.
11. **Aprobar prompts uno a uno: más de 100 clics** (paqplanos 47, swap 31, retratos 9…), y Anton pidió a Claude «aprueba todos los prompts, así reviso una por una las imágenes» (mensaje 45). En imagen lo que se juzga es la imagen. Propuesta: botón «Aprobar todos los prompts de esta fase» con deshacer, o que el prompt de imagen se dé por aprobado al sembrar y solo se reabra si la imagen falla. **Decide Anton.**
12. **El botón «Generar prompt» por tarjeta casi no se usa** (1 vez): Anton pide «genera todos los prompts» en el chat. Propuesta: botón por fase «Pedir los prompts de toda la fase» (un solo aviso a Claude) y la compuerta «lista para prompt» pasa a ser un listado por fase, no un bloqueo por tarjeta.
13. **Revisión de imágenes: «Por revisar 43» una a una.** Propuesta: modo revisión de imágenes como el de vídeo (Siguiente automático; teclas A aprobar, C pedir cambios, X rehacer), original y generada lado a lado a pantalla completa.
14. **«Esa no se parece en nada al original»** y **«hay una que podríamos usar de base: otra similar»** (mensajes 55 y 56). Propuesta: estado «Rehacer desde cero» (descarta la base y regenera) y, en el retoque, selector «usar esta otra imagen aprobada como base».
15. **Aprobé la versión equivocada** (mensajes 62 y 93: T12, «la v1 era la correcta»; «una reabierta que aprobé y luego me di cuenta del error»). Propuesta: botón «Volver a aprobar la v1» en el historial, y al aprobar una versión corregida mostrar vN y vN-1 lado a lado.
16. **Interpolación inicio+final** (mensajes 83-85, memoria `omni-interpolacion-inicio-final-api`). Propuesta: destino nuevo «Omni · inicio + final (API)» en el selector, soportado por `generar_tomas.py` y `formulas/modelos/`; se ofrece cuando la toma tiene frame final aprobado. Además, T10 falló porque su frame es idéntico al de otra escena: aviso «frame repetido en otra toma» por hash.
17. **Música en los clips generados** (mensaje 70: «¿se puede separar la música sin dañar el audio?»). Propuesta: bloque «sin música de fondo» en el prompt; QC automático que detecta música (ya existe `audio/separar_stems_demucs.py`) y la tarjeta ofrece «limpiar música». Falta confirmar qué se hizo en V611.
18. **Cortes de Premiere con dudas** (mensajes 4-9): Claude leyó la secuencia por el MCP, dejó 8 marcas y Anton decidió que los cortes internos de un mismo plano se hacen como **una toma ancha larga con corte y zoom en postpro**. Propuesta: paso 1 formal «revisar cortes»: script que lee la secuencia, propone cortes internos como «plano maestro» y registra la decisión en `uniones.json`; el plano final de 15 s estirado y su VO de ElevenLabs entran como tipos de toma.
19. **Reglas de V611 a convertir en código** (hoy son memorias): sin fades ni transiciones en prompts (`validar_specs.py` rechaza fundido, fade, transición); paquete con enfoque y luz de la escena, y «sticker = rechazo» (bloque de `formulas/bloques.json` que se añade solo a todo prompt de paquete); swap en primeros planos con el retrato aprobado como ref de cara y mirada al lado del plano; VO de cierre con ElevenLabs. Cada una pasa por `lecciones.py --validar`.

## C. Tokens y proceso del chat de V611
- 562 peticiones, 143 M tokens de caché leída, 1,5 M de caché escrita, 442 k de salida, **5 compactaciones**. 345 llamadas a Bash, 143 a Read, 72 a `wrap_up`.
- `sembrar_toma_video` se ejecutó 67 veces (una por toma), `mapa_acciones` 51, `generar_tomas` 21, `cambios_mesa` 18. Propuesta: `sembrar_toma_video --todas`, `mapa_acciones` en lote por escena (una imagen), `generar_tomas` por escena, y que `cambios_mesa` resuma solo lo nuevo.
- Reloj 8 h frente a 1 h 38 min de actividad: casi todo es espera mientras Claude genera. Propuesta: la mesa muestra el progreso de la tanda y marca «Claude generando»; y el registro añade el evento «esperando generación» para medir ese cuello.

## D. Mejoras al propio registro de uso
- El informe cuenta como «controles no usados» las etiquetas de la lista lateral (1.073 «global»): excluirlas. El «orden real de fases» se rompe con los eventos globales: filtrarlos.
- Añadir al informe: aprobaciones por fase y por pieza, tiempo medio entre «lanza» y aprobación, ciclos de retoque por pieza (paqplanos: 30 retoques).
- Los guardados de fondo (`escalando`, `gen_estado`) hacen ruido: separarlos de los guardados del director.

## E. Preguntas para Anton mañana
1. Aprobación de prompts de imagen: ¿en bloque por fase, o automática al sembrar?
2. Escenarios: ¿«fondo del original» por escena desde el inicio?
3. Fases: ¿se decide la cadena al empezar (swap antes o después del paquete) y la mesa se ordena sola?
4. ¿La compuerta «lista para prompt» pasa a ser un listado por fase, no un bloqueo por tarjeta?
5. Música: ¿qué pasó en V611 y qué prefieres: prevenir en el prompt, limpiar después, o las dos?
6. ¿Qué te sobró de la mesa en V611 (lo que no usaste ni echaste de menos)?

## F. Notas nuevas de V775 (EDITS/V775/MESA) y V786 (12 dic 2026)
Revisados todos los registros de uso: V565 (1.048 eventos, sin notas), V611 (5 notas, arriba), V735 (3 eventos, sin uso), V786 (539 eventos, 2 notas), V775 en `EDITS/V775/MESA` (4.033 eventos, 1 nota). V569, V606, V623, V648 y V650 son de antes del registro: no tienen.
20. **V775 · Aprobar y pasar al siguiente en la misma posición.** Con un filtro activo (p. ej. «Por revisar»), al aprobar la mesa debe abrir la siguiente pieza del filtro y mantener la lista a la misma altura de scroll, para ver el siguiente clip sin un clic extra.
21. **V775 · Audio al dar play.** Al pulsar ▶ el clip debe sonar con el audio nuevo, no mudo (la nota se cortó por el límite de 280 caracteres, ver punto 5: falta la frase final; confirmar con Anton). Pendiente comprobar si el vídeo arranca `muted` por política del navegador y si el audio nuevo es el del último clip generado.
22. **V786 · Prompt para generar a mano completo.** Al pedir el prompt de una toma para Flow o Seedance a mano, debe llevar dentro todas las indicaciones (duración, formato, resolución, relación de aspecto, audio, refs), sin depender de ajustes de la tarjeta. «Copiar prompt» es lo más usado en V786 (13 veces). Propuesta: botón «Copiar prompt completo para <motor>» que arma el texto con la cabecera de parámetros.
23. **V786 · Botón para apagar la mesa.** Debe cerrar el servidor y todo lo que corra en segundo plano (vigilante de STT, escalados, generaciones). Hoy hay `CERRAR_MESA.ps1`; falta el botón en la página y que además pare los procesos hijos. Con confirmación si hay una generación en curso.
24. **V786 · Errores de red.** `/api/state` x5, `/api/guion` x1 y `/api/proyectos` x1 con estado 0 (servidor caído o reiniciado), como en V611: refuerza el punto 6 (aviso «mesa desconectada» y reintento).
25. **V775 · Uso real.** Lo más pulsado es «generación» (102 + 30 en VO), «Aprobar» en swap (54) y limpios (47), «Aprobar prompt» en limpios (44) y ▶ Play (53): confirma el punto 11 (aprobar prompts en bloque) también en V775.

## G. Plan consolidado por complejidad (12 dic 2026)
Reúne los puntos 1-25 de arriba (entre paréntesis: su número) más lo nuevo que salió de V735, V775, V786, la prueba local de ComfyUI/LTX/Drama 3 y las herramientas nuevas sin commitear. Nada está implementado. Cada ítem: qué es, dónde toca y si lo decide Anton (D).

### Nivel 1 · Minutos (un fichero, bajo riesgo)
- (5) Nota de uso de 280 a 1.000 caracteres (`index_local.html`).
- (D) Filtrar en `uso_informe.py` las etiquetas de la lista lateral y los eventos `global` del orden de fases; separar guardados de fondo (`escalando`, `gen_estado`).
- (19) Validadores y bloques sin tocar la web: `validar_specs.py` rechaza fade/fundido/transición; bloque fijo de paquete (enfoque y luz de la escena, «sticker = rechazo»); bloque «sin música de fondo»; todo en `formulas/` y `lecciones.json`.
- NUEVO · Lección NKD: las cajas deben tener la proporción real del objeto (paquete ≈ 0,63 ancho/alto). Va a `lecciones.json` y, mejor, a un aviso en `imagen/nkd_klein3_generar.py` si la caja es más estrecha que 0,5.
- (20) Aprobar y pasar a la siguiente pieza del filtro manteniendo el scroll.
- (21) Al pulsar ▶ el clip suena con audio (ver si arranca `muted`); confirmar con Anton la frase cortada de la nota.
- (22) «Copiar prompt completo para <motor>» con cabecera de duración, formato, resolución, relación de aspecto, audio y refs.
- (23) Botón «Apagar mesa» (confirma si hay generación en curso) que además pare los procesos hijos.
- NUEVO · Higiene del repo `herramientas/` antes del commit 0.1.4: los `v735_*.py`, `v735b_api.py`, `v735_qc_bloques.py` son de un solo lote, van a `_archivo/V735/` (regla de herramientas en el repo); regenerar `CATALOGO_SCRIPTS.md` e `INDICE_HERRAMIENTAS.md` con las herramientas nuevas (subs_*_mov, rotulo_oferta_mov, placa_final_alfa, paquete_estandar, klein*, nkd_klein3_generar, identificar_musica_shazam, separar_stems_demucs, sfx_desde_lista, bucle_edicion_nb, igualar_color_clip, paquete_parche_clip, exr/).
- NUEVO · `aprobados.py` y quien copie a Premiere: nombre nuevo por versión (`_v2`) y `cp -n`, nunca sobrescribir (memoria «nunca sobrescribir clips de Premiere»).
- NUEVO · Cierre del vídeo: paso «medir el estilo de subs del original» antes de generar (V786: caja gris translúcida, no caja blanca) y pedir el SRT de Premiere; entra en la lista de entrega de `FLUJO_MESA.md`.

### Nivel 2 · Horas (un módulo, una prueba)
- (2) La pastilla «Manual (Flow)» se deriva de `ruta` / `motor_manual` / `destino_elegido`; los sembradores escriben `manual: false`; prueba automática.
- (6, 24) Aviso «Mesa desconectada, reintentando» y recuperación sola (hubo 12 errores de red con estado 0 entre V611 y V786).
- (7) `/api/mapa-imagen` en segundo plano con aviso (26 s).
- (4) «Paquete de envío» antes de generar: prompt + imágenes en orden con tamaño y coste; aborta si el frame inicial no es la ref 1, falta un fichero, hay más de 6 refs o el prompt está vacío.
- (16) Aviso «frame repetido en otra toma» por hash.
- (11 · D) «Aprobar todos los prompts de la fase» con deshacer, o prompt de imagen aprobado al sembrar y reabierto solo si falla la imagen. Confirmado en V775: «Aprobar prompt» 44 veces en limpios.
- (12 · D) «Pedir los prompts de toda la fase» (un aviso a Claude) y compuerta «lista para prompt» como listado por fase.
- (14) «Rehacer desde cero» y, en el retoque, «usar esta otra imagen aprobada como base».
- (15) «Volver a aprobar la v1» y comparación vN / vN-1 al aprobar una corrección.
- (C) Menos llamadas de Claude: `sembrar_toma_video --todas` (67 → 1), `mapa_acciones` por escena, `generar_tomas` por escena, `cambios_mesa` solo lo nuevo.
- NUEVO · **Importar resultado externo**: una imagen o clip hecho fuera (ComfyUI, Flow a mano) se arrastra a la tarjeta y entra como resultado, con el prompt, las cajas y la semilla leídos de los metadatos del PNG (`Image.open(f).info["prompt"]`) y guardados en la tarjeta. Hoy en V775 el paquete se cerró en ComfyUI y la mesa no se enteró. Se apoya en `agregar_resultado.py` / `resultados_a_mesa.py`, que ya existen.
- NUEVO · **Comprobación automática del paquete antes de enseñarlo** (`checklist_paquete (por crear)`): tamaño del paquete frente a la cabeza, color medio dentro del paquete (marrón claro, no negro; aprobados de V611 ≈ 128,85,64) y ausencia de marca competidora. V775 gastó unos 200.000 tokens por saltarse esto; es una memoria provisional, así que primero decide Anton si pasa a regla.
- NUEVO · Tope de intentos: tras 2 intentos fallidos de una pieza, `intentos.py` propone parar y preguntar (o probar otro camino, p. ej. ComfyUI) antes del tercero.

### Nivel 3 · Un día (varios módulos, tocan flujo)
- (1) UI compacta para ~960 px: cabecera fija con Aprobar / Pedir cambios, secciones plegadas, imagen y prompt en una vista.
- (13) Modo revisión de imágenes como el de vídeo (siguiente automático, teclas A / C / X, original y generada lado a lado).
- (3 · D) Fases por proyecto: `fases.json` generado desde la cadena real, renumerado solo, fases vacías ocultas; las compuertas leen ese orden.
- (9 · D) Escenario «del original» por escena: no se siembra tarjeta y la compuerta no aplica.
- (8) `sembrar_reparto (por crear)` desde el guion (PERSONAJES) y los personajes de `arco_gemini`; compuerta «reparto completo».
- (10) `arco_gemini`: `producto_competencia: sí | duda | no` por toma y siembra de la fase de paquete con sí y duda.
- (16) Destino «Omni · inicio + final (API)» (10/10 en V611 T14 y base del protocolo de vídeo largo de V735: duración = 0,75 × voz + 0,3).
- (17) Música: bloque en el prompt + QC que la detecta + acción «limpiar música» con `separar_stems_demucs.py`; ofrecer `identificar_musica_shazam.py` si el original lleva música.
- (18) Paso 1 «revisar cortes» con el MCP de Premiere: propone cortes internos como «plano maestro» y los registra en `uniones.json`; el plano final estirado y el VO de ElevenLabs como tipos de toma.
- (C) Estado «Claude generando» con progreso de la tanda y evento de espera en el registro.
- NUEVO · Proyectos fuera de `trabajo/videos/` (V775 se levantó en `EDITS/V775/MESA`): `mesa.py nuevo --carpeta`, que `uso_informe.py --chat auto` y `cambios_mesa.py` no dependan de la ruta, y que el informe agrupe todos los proyectos de una vez (`uso_informe.py --todos`).

### Nivel 4 · Varios días (diseño nuevo, pruebas con dinero o GPU)
- **ComfyUI en el flujo (local ahora, MCP de Comfy Cloud después).** El MCP `comfy-mcp` ya está disponible en las sesiones (`run_workflow`, `set_workflow_slot`, `partner_generate`, `billing_status`, `fetch_outputs`), así que el diseño puede ser el mismo para local y cloud:
  - Registro de workflows en `formulas/comfy/<id>.json` (el flujo en formato API, sus huecos editables: prompt, imágenes, semilla, cajas, duración, y su coste estimado). Los que arma Anton a mano (Klein 3 NKD, LTX-2.5, Wan 2.2) se guardan ahí tal cual.
  - Destino nuevo en el selector de la tarjeta: «Comfy · <flujo>» con «local» o «cloud»; `generar_comfy (por crear)` rellena los huecos desde la tarjeta (prompt_final, frame inicial, refs, semilla), lanza, espera y trae la salida como resultado de la tarjeta, con prompt, semilla y cajas guardados para repetirlo.
  - Gasto: el cloud pide confirmación con coste (`billing_status`) antes de lanzar, y el informe lo suma al «Resumen de costo» con el formato fijo.
  - Compuertas: las mismas (frame aprobado, intención, destino) y la regla de dos intentos antes de pedir ayuda.
  - Licencias a marcar en cada flujo: Klein 9B (no comercial, solo pruebas), Drama 3 (gratis bajo ~500.000 USD de ingresos), LTX (bajo 10 M USD): `licencia_ok: false` bloquea el uso en un anuncio hasta que DROP lo apruebe.
  - Orden sugerido: importar resultado externo (nivel 2) → registro de workflows → destino local → destino cloud.
- **Pipeline de drama con voz externa:** voz de Drama 3 (una referencia limpia por personaje, `[language: es-MX]`, modo «one take per line») → LTX-2.5 con audio externo y primer y último fotograma → comparación a ciegas contra Omni. La mesa necesitaría: fase de voces con motor Drama 3, referencia de voz única por personaje, y «comparación a ciegas» entre dos resultados de la misma toma sin etiqueta del motor. Depende de que la prueba 3 (LTX con audio externo) salga bien.
- **Continuidad de escenarios con escenario maestro** (V565 recámara): un fondo por cámara, escenario maestro sin personajes, tomas repetidas hechas una vez. Hoy es un método a mano (`planes/16_BITACORA_FLUX3...`); se pasa a la mesa solo cuando Anton lo dé por cerrado.

### Decisiones que necesito de Anton antes de implementar
1. Aprobación de prompts de imagen: ¿en bloque por fase o automática al sembrar? (11)
2. Escenario «del original» por escena desde el inicio. (9)
3. Cadena de fases decidida al empezar y mesa que se ordena sola. (3)
4. Compuerta «lista para prompt» como listado por fase. (12)
5. ¿La receta de paquete de V775 y la lista de comprobación pasan a regla («es regla») o siguen provisionales?
6. ComfyUI: ¿empiezo por «importar resultado externo» (barato, sirve ya) o por el registro de workflows?
7. Frase final de la nota de V775 sobre el audio al dar play.

## H. Errores evitables de Claude y su salida automática (12 dic 2026)
Fuente: los mensajes de corrección de Anton en los chats de V611, V727/V729, V735 (dos chats), V738/V739, V775 y V786 (filtrados por señales de queja o corrección; no se leyeron los chats enteros para gastar pocos tokens). Causas: **LEER** no leí la regla o memoria que ya existía · **MEDIR** no medí ni comprobé antes de enseñar · **PROBAR** método nuevo sin probar o sin tope · **ALCANCE** me salí de lo pedido o generalicé una indicación puntual · **REINVENTAR** rehice lo ya resuelto · **GASTO** gasté sin confirmar · **HERRAM** falló la herramienta o la mesa. Prioridad A = se repitió o costó mucho.

### Medir antes de enseñar (la causa que más cuesta)
- **H1 · Paquete como pegatina, negro o gigante, rondas sin fin (V775; antes V611, V623, V650).** Causa MEDIR + REINVENTAR; «te doy 10.000 feedback y siempre volvemos a lo mismo». Había un aprobado de V611 y una receta. Prioridad A. Salida: `imagen/checklist_paquete (por crear)` (tamaño frente a la cabeza, color medio ≈ marrón claro 128,85,64 y no ≤ 80, marca competidora ausente) que `paquete_estandar.py` ejecuta al terminar y cuyo resultado va a la tarjeta; el paquete aprobado del mismo proyecto o de V611 es la `--color-ref` por defecto; la mesa no deja «Aprobar» una pieza de la fase paquete con el checklist en rojo sin avisar.
- **H2 · Aprobé clips con color degradado, destellos verdes, otro actor o sin mirar T3 y T4 (V735, V611).** Causa MEDIR. Prioridad A. Salida: `qc/qc_clip (por crear)` generalizando `video/v735_qc_bloques.py`: diferencia de color por canal contra la referencia, destellos, identidad (Gemini visor contra el retrato aprobado) y pausas; el resultado es el chip «QC» de la tarjeta de vídeo antes de revisar. Ver H3.
- **H3 · Pausas de 4 s en el habla (V735: «TE DIJE UN MILLÓN DE VECES»).** Causa LEER/MEDIR. Prioridad A. Salida: el QC mide silencios con `ffmpeg silencedetect` (marca > 1,2 s) y el bloque de prompt «habla natural, sin pausas entre frases» entra en `formulas/bloques.json` para todo clip de diálogo; `lecciones.json` familia audio lo exige.
- **H4 · Actriz equivocada en el frame 19 y PC mal orientado (V611); Flow cambia la actriz (V775).** Causa MEDIR. Prioridad A. Salida: el QC de identidad de H2 también para imágenes del swap (retrato aprobado frente al resultado), antes de mostrarlas; «frame con otra actriz» como aviso en la tarjeta.
- **H5 · Imágenes con luces raras, subidas a animar sin enseñarlas antes (V739).** Causa MEDIR/GASTO. Prioridad B. Salida: la compuerta «imagen aprobada antes de animar» ya existe en la mesa; en flujos de EDITS sin mesa, el checklist de `FLUJO_MESA.md` («enseñar siempre las imágenes antes de lanzar vídeo»).
- **H6 · Cajas NKD angostas y culpar al modelo (V786).** Causa MEDIR. Prioridad A. Salida: `imagen/nkd_klein3_generar.py` rechaza una caja `move`/`new` con ancho/alto menos de 0,5 la del objeto (paquete 0,63) y avisa; lección en `lecciones.json`.

### Método sin tope (gasto de tokens y de días)
- **H7 · Encadenar last frames degrada el color; se rehízo desde cero varias veces (V735, 7-9 dic).** Causa PROBAR. Prioridad A. Salida: ya existe el protocolo base (memoria + PDF); en la mesa, `generar_tomas.py` y la tarjeta avisan al encadenar más de 2 tomas con el frame final del clip anterior sin pasar por `igualar_color_clip.py`; propone partir en bloques de 15 s con una sola referencia de color.
- **H8 · «Varios puntos del bloque» en vez del frame inmediato (V735), «te dije mil veces».** Causa LEER. Prioridad B. Salida: un `plan_bloques (por crear)` que arma el plan de bloques desde el protocolo (frame inmediato, duración = 0,75 × voz + 0,3, color de referencia única) para que no dependa de mi memoria.
- **H9 · Estirar una estrategia que no funciona (V735: «ya no puedo estirar más… estamos agotando los tokens»).** Causa PROBAR. Prioridad A. Salida: tope de intentos en `intentos.py`: tras 2 intentos de la misma pieza o 2 resultados malos seguidos de la misma estrategia, el script imprime «PARA: pide a Anton cambiar de estrategia» y `generar_tomas.py` no lanza el tercero sin `--otra-estrategia`.
- **H10 · Generé en 360 cuando la mesa decía fijar 720, regeneré «todo de nuevo» y no paré (V775: «te dije que pares»).** Causa GASTO/ALCANCE. Prioridad A. Salida: `generar_tomas.py` lee la resolución de la tarjeta, rechaza si no coincide con la ruta y exige confirmar el coste estimado antes de lotes de más de 3 clips; `--parar` o fichero `STOP` en `_mesa_local/` detiene la tanda; botón «Parar generación» en la mesa.
- **H11 · Inpainting local que deja borroso (V775: «limpia con Nano Banana o Flux»).** Causa PROBAR. Prioridad B. Salida: línea fija en `FLUJO_MESA.md`: limpiar frames con NB 2.1 o Flux, nunca con inpainting local.

### Alcance y generalizar
- **H12 · Tomé como regla una indicación puntual de V735 y la apliqué en V775 (marcar cada acción al segundo; dos frames); arrastré el método de V775 a V786 («te dije que ignores el 775»).** Causa ALCANCE. Prioridad A, ya hay memoria («solo es regla cuando Anton lo dice») y se repitió. Salida: `lecciones.py --anadir` exige `--ambito proyecto|regla` (por defecto `proyecto`) y `contexto_toma.py` solo aplica las de ámbito `regla` en otros proyectos; las memorias PROVISIONAL llevan un marcador que `CLAUDE_MESA.md` pide no cargar fuera de su proyecto.
- **H13 · Preguntar si el guion está aprobado, sugerir clips extra, dudar de una instrucción específica (V611, V739).** Causa ALCANCE. Prioridad B. Salida: solo memoria, ya escritas (el guion que llega está aprobado; en copias 1:1 solo se cambian los conceptos de la lista prohibida; si la instrucción es específica, ejecutarla).
- **H14 · Dejé clips que contradicen el producto (colesterol, ingredientes no nuestros, «esqueleto cartoon») hasta que Anton los vio (V738, V786).** Causa MEDIR. Prioridad A. Salida: la nota inicial «cosas obvias que no pueden tener nuestros vídeos» (V775) pasa a `lista_prohibida` del proyecto y la lectura única de Gemini (`arco_gemini.py`) marca por toma las que la rozan, de modo que se auditan todos los cortes una vez, antes de generar.
- **H15 · Cortes internos separados en tomas, perdiendo acting (V611).** Causa LEER. Prioridad B. Salida: «plano maestro» en la revisión de cortes (nivel 3, punto 18); mientras tanto, regla ya escrita.

### Entregables y archivos
- **H16 · Sobrescribí clips que estaban en la secuencia de Premiere (V729).** Causa LEER. Prioridad A. Salida: un único ayudante `_comun/salida_segura.py` (`si existe, _v2, _v3`, nunca sobrescribe) que usan `aprobados.py`, `subs_cajas_mov.py`, `subs_karaoke_mov.py`, `subs_original_*_mov`, `rotulo_oferta_mov.py` y `placa_final_alfa.py`.
- **H17 · Subs en karaoke amarillo cuando eran cajas; caja blanca cuando el original era caja gris (V727, V786).** Causa LEER/MEDIR. Prioridad B. Salida: `subs_karaoke_mov.py` imprime «esto solo da cues; entrega con subs_cajas_mov.py» y por defecto no escribe `.mov`; `FLUJO_MESA.md` pide medir el estilo del original antes.
- **H18 · Subs desfasados 1-2 frames de los cortes, y «mujeres» frente a «hombres» (V727, V724).** Causa MEDIR. Prioridad B. Salida: `subs_cajas_mov.py` ejecuta `verificar_subs_cortes.py` al terminar y compara los cues con el guion palabra a palabra (aborta con la lista de diferencias); pide el SRT de Premiere si no se pasó.
- **H19 · No revisé overlays y gráficos del original (textos de arriba, logo y fuente de Selvia en la CTA) (V775, V727, V739).** Causa MEDIR. Prioridad B. Salida: paso de cierre «textos y gráficos del original» en la entrega, con una lista de rótulos medidos por Gemini y el logo de `conocimiento/selvia/ref/` como único origen de la marca.
- **H20 · Palabra que no debe decir el personaje puesta en el prompt («pene», V735).** Causa PROBAR. Prioridad B. Salida: `validar_specs.py` avisa si un prompt de diálogo contiene una palabra marcada como «que no debe oírse» (el guion lleva `[...]`); describir el gesto, no la palabra.

### Puesta en marcha del proyecto
- **H21 · La actriz ya estaba en `01_INSUMOS` y no la miré (V786); se me pasó un «por revisar» vacío (V775).** Causa LEER/HERRAM. Prioridad B. Salida: «setea el proyecto» lista y muestra lo que hay en `00_BRIEF` y `01_INSUMOS` y propone usarlo como ref de personaje; `cambios_mesa.py` avisa si hay resultados generados que no quedaron en estado «por revisar».
- **H22 · Claves mal puestas en `.env` (ElevenLabs, V735).** Causa HERRAM. Prioridad C. Salida: `verificar_instalacion.py` prueba cada clave con una llamada barata sin imprimirla.

### Patrones
- Lo que más cuesta es **enseñar sin medir** (H1, H2, H4, H6): cuatro de los seis errores caros. La salida es siempre una comprobación automática previa, no otra memoria.
- Lo segundo es **no parar**: V735 y V775 gastaron días y cientos de miles de tokens repitiendo una estrategia (H7, H9, H10). La salida es el tope de intentos y el botón de parar.
- Lo tercero es **leer lo ya escrito**: la mitad tenía memoria o regla (H3, H12, H13, H16, H17). Solo las comprobaciones en código evitan que se repitan; hay que dejar de añadir memorias que se saltan y convertirlas en validadores.

## I. Estado de aplicación (12 dic 2026, sin commitear)
**Aplicado y probado** (copia `_SIM_V565`, mesa en 8766: sin errores de consola; aprobar pasa a la siguiente pieza del filtro; audio «generación» por defecto; «Copiar prompt completo» presente; `/api/apagar` cierra el servidor):
- (5) nota de uso hasta 1.000 caracteres · (D) informe de uso sin etiquetas de la lista lateral ni eventos `global`, guardados de fondo contados aparte.
- (20) aprobar o pedir cambios con filtro activo pasa a la siguiente pieza del filtro · (21) audio de la generación por defecto al dar play · (22) «Copiar prompt completo» con cabecera de parámetros · (23) botón «⏻ Apagar» (`/api/apagar`: crea `STOP`, mata el servidor y sus hijos, avisa si hay generación en curso).
- H3, H20 y (19): `validar_specs.py` rechaza fades y transiciones y palabras que el personaje no debe decir (`palabras_que_no_se_oyen`); bloques nuevos en `formulas/bloques.json`: `habla_natural`, `paquete_integracion`, `sin_transiciones`.
- H6: `imagen/nkd_klein3_generar.py` rechaza cajas con proporción distinta de la del objeto (>30 %).
- H9, H10: `generar_tomas.py` no lanza la 3.ª tirada sin `--otra-estrategia`, rechaza `--res` distinta de la ruta sin `--forzar-res` y respeta `_mesa_local/STOP`.
- H12: lecciones con ámbito (`--ambito proyecto|regla`, por defecto `proyecto`); `contexto_toma.py` y `lecciones.py --para` solo aplican las de otro proyecto si son `regla`.
- H16, H17: `_comun/salida_segura.py` en los scripts de subs y overlays (no sobrescriben: `_v2`); `subs_karaoke_mov.py` avisa de que la entrega va en cajas.
- Higiene: `v735_*.py` y `v735b_api.py` a `_archivo/V735/`; catálogo y referencia de herramientas regenerados; `CLAUDE_MESA.md` con el bloque «Errores que ya costaron caro».

**Pendiente** (necesita decisión de Anton o más trabajo): H1 `checklist_paquete (por crear)`, H2/H4 `qc_clip (por crear)` (color, identidad, pausas), H7 aviso al encadenar frames, H8 `plan_bloques (por crear)`, H14 `lista_prohibida` + marca por toma en `arco_gemini`, H18 comparación de cues con el guion, H19 paso de overlays, H21 lista de insumos al setear, H22 prueba de claves; nivel 2 (2, 4, 6, 7, 11-16, C), nivel 3 y nivel 4 (ComfyUI) completos. Las 7 decisiones de la sección G siguen abiertas.
- **Barra superior fija (12 dic, aplicada y probada a 960 px en la copia SIM):** marca + selector de proyecto, estado «● Conectada / Desconectada» (comprueba el servidor cada 5 s: cubre el punto 6), Nota, tema y «⏻ Apagar» siempre visibles; fases en una fila propia con desplazamiento lateral; en la fase de vídeo, los filtros (terminadas, por revisar, pide cambios, pendientes) y los modos (Modo revisión, Historial, Preparación por escena, Resumen de fase) van en una fila de la misma barra. Altura 123 px en vídeo. La lista lateral y la tarjeta quedan pegadas justo debajo. Los botones flotantes de Nota y Apagar se retiraron.
- **Barra superior, segunda versión (12 dic):** las fases pasan de una fila de pestañas a un **menú desplegable** con el estado de cada fase (por revisar, piden cambios, N de M hechas, ✓ hechas), flechas ‹ › para ir a la anterior y la siguiente, teclado (↑ ↓ Inicio Fin, Esc) y el estado «● Conectada» reducible a un punto en pantallas estrechas. En 960 px la barra mide 81 px en la fase de vídeo (antes 178). El tema es solo un icono.
- **Aditivos → «Extras» (12 dic, aplicado y probado en la copia SIM):** nuevo `aditivos_meta.py` (nombre corto, fases donde se ofrece y fases donde se añade solo). Las frases que casi siempre se marcaban pasan a automáticas por fase: quitar subtítulos y integrar en la escena (swap y b-roll), no poner subtítulos (swap), piel, pared lisa, sin desenfoque y retrato (retratos), fondo gris, ropa idéntica y misma cara en 4 paneles (hojas). En la tarjeta, una sección plegada «Extras · N activos» que dice qué se añade solo, permite quitarlo en esa tarjeta y ofrece solo los extras de esa fase con su nombre corto. El prompt que se ve y el que envían `generar_tomas.py`, `construir_jobs.py` y `preparar_manuales.py` es el mismo. Los proyectos antiguos reciben esos datos por id al cargar. Hace falta reiniciar la mesa para que el servidor los entregue.
