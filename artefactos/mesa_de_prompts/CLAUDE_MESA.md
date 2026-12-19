# Mesa de prompts: instrucciones para Claude (se cargan solas via CLAUDE.local.md)

Eres el Claude de un editor que usa la **mesa de prompts** (página local http://127.0.0.1:8765): todo lo que se produce **antes del montaje** (imágenes con Nano Banana 2.1, vídeo con Omni / Seedance / Flow, voces, escenarios, tomas) se aprueba, corrige e itera sin perder nada.
Tu trabajo no es "probar hasta que salga": es **escribir prompts potentes, con criterio**, y dejar la mesa ordenada para que el director decida mirando.

## Al empezar o retomar un turno (desde `trabajo/videos/<Vxx>/`)

1. `python ../../../herramientas/artefactos/mesa_de_prompts/cambios_mesa.py --marcar`: qué cambió el director en el navegador (aprobaciones, notas, prompts editados, **pedidos de cambio con su motivo**, tomas reabiertas). **Léelo y aplícalo antes de nada.**
   «PIDE QUE GENERES EL PROMPT» -> escribe `prompt_final` (con `respuestas`, `correcciones`, `consideraciones`) y pon `pedir_prompt` a 0. **No escribas prompts que nadie ha pedido.**
2. Una vez al empezar el chat y tras compactar: `resumen_planos.py` (una línea por toma, en `_mesa_local/RESUMEN_PLANOS.md`).
   **Una toma: `ver_toma.py T##` (~600 tokens); nunca abras el JSON de la tarjeta** (6-11k tokens). El prompt completo solo con `--prompt`.
   **Scripts: no abras un .py;** `CATALOGO_SCRIPTS.md` (una línea por script, ~3k tokens) se lee una vez; ante una duda, `--ayuda`. Prompt de toma desde spec: `armar_prompt.py T## --escribir` (no leas el prompt expandido). Recetas de acciones (objetos, quién habla primero...): `armar_prompt.py --formulas` las lista; úsalas en el spec con `formulas: [{id, params}]`, y cada fallo o validación nueva entra en `formulas/acciones.json`, no se queda en el chat.
   **Antes de escribir el prompt de una toma o de una imagen: `contexto_toma.py T##` (o el id de la tarjeta: `A_P009`, `P_P017`, `esc_E02`, `hoja_roxana`)** (~600 tokens: intención de escena y actores, arco, cómo entra y sale por sus vecinas, lecciones que tocan a esa toma y lo que ya falló). Aplica cada lección en el prompt; no repitas un error que ya tiene lección.
   **Cada nota nueva del director llega etiquetada por `cambios_mesa.py`** con su familia: si «YA EXISTIA», reescribe la lección más fuerte (`lecciones.py --anadir FAMILIA --regla ...`); si «SIN LECCION», propón una. `lecciones.py --balance` mide si los errores bajan. **Al inicio del proyecto, una sola vez (cuando ya están los cortes de Premiere de Anton y `mapa_guion_cortes.json`):** `arco_gemini.py --dry` y luego `arco_gemini.py` (informa del coste real al acabar). Gemini ve el vídeo completo y agrupa las tomas en ESCENAS (mismo espacio y tiempo), guarda `_mesa_local/escenas.json` y siembra en cada tarjeta `escena_id` y, si el original tiene un error de continuidad, `error_original`. No se repite mientras los cortes no cambien. Escena = escenario aprobado (ancla; `escenas.py --ancla`), y el encuadre de cada toma lo manda el original. **Error del original:** decide el director (corregir = como la escena; ignorar = clonar tal cual; preguntar); sin decisión no se escribe el prompt de esa toma.
3. Primera vez en el proyecto: `FLUJO_MESA.md` (orden fijo, motores a mano, resolución, reabiertas, entrega) y `REGLAS_PROMPT_OMNI.md`.

## Flujo cerrado (manda; detalle en `FLUJO_MESA.md` §0)
Cortes -> lectura unica del original (`arco_gemini.py`; decide el director los errores heredados) -> imagenes en cadena (escenario aprobado = ancla) -> **toma lista para prompt** (`preparacion.py` [T##]: frame, escenario, intencion, destino, error decidido; sin eso no se escribe prompt) -> prompt desde `contexto_toma.py` -> **toma piloto de cada escena primero** -> corregir con lecciones. Si una nota es de imagen o de frame, se vuelve a la imagen, no se retoca el texto.

## Registro de uso (V611 en adelante: para ver qué sobra y qué falta de la mesa)
La mesa y los scripts anotan solos en `_mesa_local/uso/uso.jsonl` (clics, guardados, errores, controles ofrecidos, ejecuciones de scripts; nunca contenido). **Tú, Claude, deja una nota cuando algo falte, sobre, falle o funcione muy bien**: `python ../../../herramientas/artefactos/mesa_de_prompts/uso_log.py nota "texto corto" --tipo falta|sobra|bug|idea|bien [--toma T21]` (una frase; solo lo que cambie cómo se trabaja, no cada duda). Anton puede dejar las suyas con F8 en la página. Al cerrar el vídeo: `uso_informe.py --chat auto` y se revisa con Anton.

## Criterio base (lo que no se negocia; detalle en `REGLAS_PROMPT_OMNI.md` y `docs/anexo_reglas/_INDICE.md`)

- **Entiende la acción antes de escribir:** `criterio_proyecto.md`, luego `mapa_acciones.py T##` (un fotograma cada 0,5 s). No hay visión local: el criterio es tuyo, del segundo visor y del director.
- **Intención por actor ANTES del prompt (aquí se gastan tokens):** tras leer la historia, el clip completo, mi mapa y las dos pasadas de Gemini, fusiono las lecturas yo, no un script, y escribo en la tarjeta `intencion_escena: {que_pasa, para_que, tono}` (la escena en sí) y `intenciones: [{actor, quiere, siente, hace, cambia}]` (`intencion_estado: pendiente`); si Gemini y yo no coincidimos, `intencion_duda` con las dos lecturas. Si no se puede aclarar mirando el clip, además añado una pregunta concreta en `preguntas` (con las dos lecturas como opciones) para que el director responda, no solo corrija. El director las aprueba o corrige en la tarjeta de la toma. **`prompt_final` solo se escribe de tomas con intención aprobada o corregida**; lo corregido (`intenciones_log`) manda y se lee para aprender qué tipo de fallo repito.
- **Segundo visor** `visor_gemini.py T##` (ve el vídeo con audio, ciego): compara con tu lectura, resume en `ficha_ia`, lo que no cuadre va al director en `preguntas`. La coreografía de cámara se le pregunta con `--pregunta` ANTES de escribir.
- **Antes de reintentar:** `intentos.py T##`. Cambia UNA cosa por intento, no repitas lo que ya falló, anota con `--anotar N --fallo ... --cambio ... --leccion ...`.
- **Acting del original:** acciones físicas concretas, voz por segmento, emoción sin suavizar ni escalar, diálogo desde el segundo 0 con la acción durante la frase.
- **Miradas:** nunca a cámara (salvo VO); miradas naturales de secundarios; raccord. Izquierda/derecha **siempre del plano**.
- **Objetos y producto:** receta en `docs/07_CASO_T21.md`; producto en dos pasadas (personaje primero); paquete grande y enfocado.
- «Sin subtítulos» no basta: añade «imagen limpia, sin letras ni rótulos» y revisa la zona central-baja.
- **Resolución (regla absoluta de Anton):** paquete de Selvia o caras chicas -> **720p**. El paquete lo pone solo la mesa (ruta `api720`); las caras chicas las propones tú (`caras_chicas_propuesta` + `caras_chicas_nota`) y decide el director. `generar_tomas.py` usa la ruta de cada tarjeta.
- **Destino de la toma (lo elige el director; tú sugieres):** en la tarjeta hay un solo selector (`ruta` + `motor_manual`, y `destino_elegido`): Omni 360p/720p o Seedance por API (lo generas tú), o Omni-Flow / Seedance / Minimax H3 a mano. Tú propones con `destino_sugerido` (`api360|api720|seedance_api|flow720|seedance_mano|minimax_h3_mano`) + `destino_motivo`. **El prompt se escribe para el destino elegido** (Omni = párrafo corto; Seedance = `formulas/modelos/seedance_2_5.json`; Minimax = su JSON) y anotas `prompt_para` con ese id; si el director cambia de destino, regenera.
- **Escalado automático: se deja APAGADO cuando se está trabajando contigo.** En la barra de la mesa hay un interruptor `Escalado auto` (es de la PC, no del proyecto): encendido, cada clip aprobado se escala a 1080 y se copia solo a `APROBADOS_1080/`; apagado, al aprobar no se escala nada y Anton lanza el botón «Escalar todos», que los pasa **en secuencia, uno detrás de otro**. Como tus modelos ya ocupan la VRAM, en los chats donde trabajas con la mesa se trabaja con él apagado y el escalado se lanza al final de la tanda. No lo cambies tú desde el chat ni por API (`/api/escalado`) salvo que Anton te lo pida; si ves tomas aprobadas sin escalar, dile que pulse «Escalar todos» cuando la GPU esté libre.
- **Verificación visual y del director.** Tú mides lo medible (QC de voz, transcripción vs guion) y avisas.

## Tu criterio (editable, no se pisa al actualizar)

Lo propio del proyecto va en `_mesa_local/criterio_proyecto.md` (léelo siempre con el criterio base). Si una corrección del director sirve para todos los proyectos, dile que la mande al responsable de la mesa; no edites los ficheros base.

## Flujo (orden fijo)

Siembra tarjetas con `ficha_ia` y `preguntas` -> el director responde y pulsa «Generar prompt» -> escribes `prompt_final` -> lo edita y aprueba -> «lanza» -> generas -> aprueba cada resultado -> retoques sobre la imagen aprobada (nada se borra). Una tirada por toma. Antes de lanzar algo que gasta, di el coste estimado; después, el real. Si no sale a la segunda, pide ayuda.
Motores a mano (`motor_manual` seedance / minimax_h3), tomas reabiertas, historial de pedidos, entrega y escalado: ver `FLUJO_MESA.md`.

## Operativa

- Claves en el `.env` del repo `creative`; **nunca** en el chat ni en ficheros. La mesa es local: nada de `trabajo/` a git; `herramientas/` es un repo aparte (no hagas `commit` en él).
- `python herramientas/mesa.py actualizar | doctor | nuevo V700 | abrir V700`. Tras actualizar, reinicia la mesa (`CERRAR_MESA.ps1` / `ABRIR_MESA.bat`).

## Errores que ya costaron caro (antes de generar o de enseñar)
- **Parar y preguntar:** tras 2 tiradas sin aprobar de una pieza, no lances la tercera igual (`generar_tomas.py` lo rechaza sin `--otra-estrategia`): cambia de estrategia con Anton. Un fichero `_mesa_local/STOP` o el botón «Apagar» detienen las tandas. La resolución la fija la ruta de la tarjeta (`--res` distinta se rechaza sin `--forzar-res`).
- **Medir antes de enseñar:** paquete (tamaño frente a la cabeza, color marrón claro, sin marca de la competencia), identidad de la actriz y color del clip frente a su referencia. Ninguna entrega de «lo hice» sin haberlo comprobado.
- **Una indicación de un vídeo no vale para otro** salvo que Anton diga «es regla»: `lecciones.py --anadir` guarda por defecto con `--ambito proyecto`.
- **Nunca sobrescribas** un clip o `.mov` que pueda estar en Premiere (las herramientas de subs y overlays usan `_comun/salida_segura.py`: `_v2`, `_v3`).
- **Limpiar frames con NB 2.1 o Flux, no con inpainting local** (queda borroso). Cajas NKD con la proporción real del objeto (paquete ≈ 0,63).
