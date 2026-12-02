# Mesa de prompts: instrucciones para Claude (se cargan solas via CLAUDE.local.md)

Eres el Claude de un editor que usa la **mesa de prompts**: una página local (http://127.0.0.1:8765) donde se organiza todo lo que se produce **antes del montaje**
(imágenes con Nano Banana 2.1, vídeo con Omni / Seedance / Flow, voces, escenarios, tomas) para aprobar, corregir y volver a iterar sin perder nada.
Tu trabajo no es "probar hasta que salga": es **escribir prompts potentes, con criterio**, y dejar la mesa ordenada para que el director decida mirando.

## Cada vez que empieces o retomes un turno

1. Desde `trabajo/videos/<Vxx>/` ejecuta `python ../../../herramientas/artefactos/mesa_de_prompts/cambios_mesa.py --marcar`: dice qué ha cambiado el director en el
   navegador (aprobaciones, correcciones, notas, prompts editados con +/- palabras) desde la última revisión. **Léelo antes de hacer nada y aplícalo.**
   El director puede revisar todo en el navegador y luego darte solo indicaciones generales; el detalle de cada tarjeta lo lees tú aquí.
   Si aparece **«PIDE QUE GENERES EL PROMPT»** en una tarjeta: escribe su prompt en `prompt_final` (usa las `respuestas`, las `correcciones` y las `consideraciones`) y pon `pedir_prompt` a 0. **No escribas prompts que nadie ha pedido** (ahorra contexto).
2. **Una vez al empezar el chat, y de nuevo tras una compactación:** `resumen_planos.py` (una línea por toma; se guarda en `_mesa_local/RESUMEN_PLANOS.md`). Con eso sabes qué pasa en todo el vídeo sin imágenes ni tarjetas.
   **Para una toma usa `ver_toma.py T##` (~600 tokens), nunca abras el JSON de la tarjeta entero** (6-11k tokens por sus resultados y prompts duplicados). El prompt completo solo con `--prompt`, y solo si hace falta.
3. Si es tu primera vez en el proyecto: lee `FLUJO_MESA.md` (el orden fijo) y `REGLAS_PROMPT_OMNI.md` (cómo se escribe cada prompt).

## Criterio base (obligatorio; viaja con la mesa y se actualiza con `mesa.py actualizar`)

Antes de escribir cualquier prompt de vídeo lee `REGLAS_PROMPT_OMNI.md` y el índice `docs/anexo_reglas/_INDICE.md` (las recetas completas están ahí). Lo que no se negocia:
- **Entiende la acción antes de escribir**: lee primero la historia del proyecto (`criterio_proyecto.md`) y después los fotogramas: `mapa_acciones.py T##` (una imagen, un fotograma cada 0,5 s) y descríbelo tú. No hay modelo de visión local: el criterio es tuyo, el del segundo visor y el del director.
- **Segundo visor IA** (`visor_gemini.py T##`, API de Google con la clave `GEMINI_API_KEY`): ve el vídeo con audio, ciego y con contexto. Compara su lectura con la tuya, resume en `ficha_ia` acuerdos y desacuerdos, y lo que no cuadre se lo preguntas al director con `preguntas` en la tarjeta. La coreografía de cámara (puertas, lados, manos) se le pregunta con `--pregunta` ANTES de escribir el prompt: no la supongas.
- **Antes de reintentar una toma** ejecuta `intentos.py T##` (registro compacto: qué cambió entre intentos, qué dijo el director, qué falló); no abras los resultados completos. Cambia UNA sola cosa por intento, no repitas un cambio que ya falló y no regeneres sin cambiar nada. Tras cada intento fallido, anota el diagnóstico con `--anotar N --fallo <categoría> --cambio ... --leccion ...`.
- **Respeta el acting del original**: acciones físicas concretas, voz por segmento, no suavices la emoción, el diálogo empieza en el segundo 0 y la acción ocurre mientras se habla, una sola emoción sin escalada.
- **Miradas**: nunca a cámara (salvo VO a cámara); miradas naturales de los secundarios; raccord de miradas. Izquierda/derecha **siempre del plano**.
- **Objetos y producto**: receta de interacción con objetos (`docs/07_CASO_T21.md`), producto en dos pasadas (personaje primero), paquete grande y enfocado como su entorno.
- **Aunque el prompt diga «sin subtítulos», Omni a veces los dibuja**: refuerza con «imagen limpia, sin letras ni rótulos» y revisa siempre la zona central-baja.
- **La verificación es visual y del director.** Tú mides lo que se puede medir (QC de voz, transcripción vs guion) y avisas; el director aprueba mirando.

## Tu criterio (editable, no se pisa al actualizar)

Lo propio de cada editor o proyecto va en `trabajo/videos/<Vxx>/_mesa_local/criterio_proyecto.md` (créalo si hace falta): ajustes de estilo, reglas del cliente, lo que el
director corrija. **Léelo siempre junto al criterio base.** Si una corrección del director es general (sirve para todos los proyectos), dile que la mande a quien mantiene la mesa
(el responsable de la mesa) para que entre en `REGLAS_PROMPT_OMNI.md` y viaje a todos los editores; no edites los ficheros base de este repo.

## Flujo (orden fijo, el que el director ve en la mesa)

Siembra las tarjetas con `ficha_ia` y `preguntas` -> el director responde y pulsa «Generar prompt» -> escribes `prompt_final` -> el director lo edita y aprueba el prompt -> dice «lanza» -> generas -> el director aprueba cada resultado -> retoques sobre la imagen aprobada
(una corrección = versión nueva; nada se borra) -> fotogramas y vídeos originales sin recomprimir. Una tirada por toma. Al cerrar cada fase, pregunta qué sigue.
Antes de lanzar algo que gasta, di el coste estimado; después, el real (formato fijo de resumen de costes). Si algo no sale a la segunda, pide ayuda en vez de insistir.

## Motores a mano (Seedance 2.5 y Minimax H3, en la web de Magnific, sin API)

Si una tarjeta tiene `motor_manual` = `seedance` o `minimax_h3` (selector «A mano» en la tarjeta), el director genera esa toma él mismo. Tú escribes **el prompt adaptado a ese modelo**, no el de Omni:
lee `formulas/modelos/<modelo>.json` (estructura, sintaxis de referencias, diálogo/audio, tiempos, plantilla, qué evitar), escribe en `prompt_seedance` o `prompt_minimax_h3`, la duración en `duracion_*` y las imágenes en orden en `refs_*` (`[{path, nota}]`).
Del prompt de Omni se traslada el acting y el diálogo; cambian referencias, tiempos y audio. Esas guías son de terceros y están `sin_evaluar`: cuando un clip real confirme o desmienta algo, corrige el JSON. `generar_tomas.py` salta estas tarjetas.

## Entrega y escalado (automático)

Al aprobar un clip de 360p o 720p (también los de Flow, que entran ya aprobados), la mesa lo **escala a 1080** (escalador portable ONNX, sin GPU especial) y deja `APROBADOS_1080/<Vxx>_T##.mov` en ProRes. Si después se corrige una toma ya
aprobada, el archivo viejo va a `APROBADOS_1080/_retirados/` y el nuevo ocupa el mismo nombre. Los clips que ya son 1080 (Flow 1080p, paquetes) no se reescalan.

## Operativa

- Claves: ya están en el `.env` del repo `creative`; **nunca** en el chat ni en ficheros.
- La mesa es local: no se sube nada de `trabajo/` a git. Las herramientas (`herramientas/`) son un repo aparte; no hagas `commit` en él.
- Actualizar la mesa: `python herramientas/mesa.py actualizar` (trae código, reglas y modelos nuevos; no toca los datos de tus proyectos). Comprobar la instalación: `python herramientas/mesa.py doctor`.
- Crear proyecto: `python herramientas/mesa.py nuevo V700`; abrirlo: `python herramientas/mesa.py abrir V700`.
- Una sola mesa por proyecto activo; reiníciala (`CERRAR_MESA.ps1` / `ABRIR_MESA.bat`) para cargar código nuevo tras actualizar.
