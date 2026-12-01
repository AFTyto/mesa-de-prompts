# Plan de ahorro de tokens de la mesa (decidido con el director, 1 dic 2026; para la 0.1.2)

Restricción: **un chat por vídeo, siempre.** El coste lo da el tamaño del chat x el número de llamadas (medido: lecturas de caché ~79 % del coste).
Objetivo: que cada toma añada al chat cientos de tokens, no miles. Principio único: **leer una vez, escribir la referencia en disco, no volver a leer la fuente.**
No se recorta el análisis por toma (mapa, visor, preguntas): un buen prompt para Omni vale más que el gasto del chat.

## 1. Biblioteca de fórmulas y fichas (lo primero)
- Por proyecto, `_mesa_local/biblioteca/`: `personajes.json` (quién es, qué lleva, versiones, imágenes de referencia por id), `lugares.json`.
- Global, viaja con la mesa, `herramientas/artefactos/mesa_de_prompts/formulas/`: `acciones.json` (recetas que Omni obedece: texto, modelo, caso donde se validó, estado
  validada/parcial/falló, condiciones), `bloques.json` (imagen limpia sin letras, voz fija, miradas...), un fichero por modelo nuevo.
- Spec de toma mínimo: `{escena, personajes:[ids], lugar, formulas:[{id, params}], acting, dialogo}`. `armar_prompt.py T##` lo expande al prompt completo y lo guarda en
  `prompt_final` (editable por el director). **Claude no lee el prompt expandido.** El acting, el diálogo y las miradas de cada toma se escriben a mano: no se plantillan.
- Índice de una línea por id (~1-2k tokens): lo único que se lee siempre; el detalle solo si hay duda. `validar_specs.py` comprueba que cada id existe.
- Cada tarjeta congela su prompt expandido (reproducible); lo que edita el director manda sobre la plantilla.
- Piloto: V569 T01-T04 (personajes, lugares, 2-3 fórmulas, `armar_prompt.py`); medir el contexto que añade una toma antes y después.

## 2. Ficha de imagen por subagente (fase de imágenes)
- Un subagente mira cada imagen aprobada y escribe una ficha **estructurada** (quién, ropa, pose, lado de cada cosa, mirada, objetos, fondo) en la tarjeta, en un campo
  editable de la mesa. El chat principal se fía de la ficha y no vuelve a ver la imagen. Si la imagen cambia, la ficha queda marcada como caducada.

## 3. Leer una vez: resumen del plano y de cada toma
- **[HECHO] `resumen_planos.py` y `ver_toma.py`.** `resumen_planos.md` generado: una línea por toma (T##, tiempo, escena, quién, acción en una línea, diálogo), ~50 tokens x 100 tomas ≈ 5k. El chat lo lee una vez al
  empezar y de nuevo tras una compactación (barato), en vez de imágenes.
- Ficha de toma cerrada (`ficha_ia` + conclusiones del visor + decisiones del director): con ella se escribe el prompt y la imagen no se reabre, salvo que el director
  lo pida o se revise un resultado generado (para eso, subagente que devuelve texto).

## 4. Scripts sin leer su código
- Catálogo generado (`CATALOGO_SCRIPTS.json`) a partir del docstring de cada script: nombre, qué hace, entrada, salida, ejemplo, coste, cuándo NO usarlo.
  Se lee una vez; ante una duda, `script --ayuda`. **No se abre un .py salvo para arreglarlo.**
- Los scripts imprimen poco por defecto (`--resumen`, códigos de salida claros) para no inflar el chat.
- Norma para toda herramienta nueva: docstring con ese contrato (entra en el catálogo solo).

## Reglas de proceso que se añaden a `CLAUDE_MESA.md` al implementarlo
- No releer lo ya leído en el chat; tras compactar, releer los resúmenes en disco, no las fuentes.
- No leer tarjetas enteras: `ver_toma.py T##` (campos necesarios, ~500 tokens).
- Cargar reglas por tema, no todas (hoja corta de reglas de Omni; anexo bajo demanda).

## 5. Repeticiones (reintentos de una toma) - medido el 1 dic 2026
- Intentos registrados por toma: V565 85 tomas / 110 intentos (23 % son reintentos; 69 tomas salieron a la primera); V569 36 / 44 (18 %); V623 15 / 39 (**62 %**, 7 de 15 tomas con 3 o mas intentos).
  Los reintentos se concentran en pocas tomas dificiles. Un reintento cuesta mas que un primer intento (ver imagenes, diagnosticar, reescribir), asi que ahi esta el ahorro.
- **[HECHO, piloto en V569 T04] `intentos.py` + bloque «Intentos» en la mesa.** Registro compacto de intentos en la tarjeta: una linea por intento (que cambie, que fallo, veredicto). Antes de reintentar se lee ese registro, no los resultados completos, y no se repite un cambio que ya fallo.
- **Diagnostico antes de regenerar**: clasificar el fallo (objeto, mirada, voz, camara, moderacion, continuidad) y buscar su arreglo en la biblioteca de formulas; una sola variable por intento.
- **Las recetas dificiles entran en la biblioteca con sus fallos** (que NO funciono tambien se guarda). Categoria nueva: planos secuencia y tomas imposibles de grabar sin VFX
  (p. ej. salir del auto por el asiento del conductor, T04 de V569); cuando una funcione, se pide igual en toda toma parecida.
- Probar lo dificil con piezas baratas primero (imagen del frame final o tramo corto) antes de gastar un clip completo.

## 6. Hallazgos de la comunidad y de Anthropic (busqueda 1 dic 2026; las cifras de blogs no estan verificadas)
- Subagentes con contexto propio, y un modelo mas barato para ellos (varias guias proponen Haiku): para las fichas de imagen. Hay que probar si la calidad de descripcion basta.
- Filtrar la salida de herramientas antes de que llegue al chat (scripts callados por defecto).
- Reglas por ruta: que una regla solo se cargue cuando se trabaja en los ficheros que le tocan (a verificar en la documentacion actual de Claude Code).
- Divulgacion progresiva (indice corto + detalle bajo demanda) reduce tokens en bibliotecas grandes; es lo que hace el catalogo de scripts y de formulas.
- Resumir o compactar con la cache caliente (antes de una pausa larga) es mas barato que despues; cambiar de modelo o de esfuerzo a mitad de chat rompe la cache.
- Si el chat se retoma tras mucho rato, la cache expira y se paga todo el contexto otra vez: escribir un traspaso en disco al cerrar la jornada.
