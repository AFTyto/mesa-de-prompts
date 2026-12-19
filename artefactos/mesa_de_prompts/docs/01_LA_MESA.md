# 01 · La mesa: qué es y cómo se maneja

## Por qué es local

Desde el 24 nov 2026 la mesa es **local**, por decisión de Anton: la versión en la nube de claude.ai tiene un tope de 256 MiB y no sirve vídeo en HD. La mesa local no
tiene límite de tamaño y sirve imágenes y vídeos a resolución completa. Nunca es un artefacto de claude.ai.

## Arrancar y cerrar

Se hace desde la carpeta del proyecto (`trabajo/videos/<Vxx>/`), que es donde viven los datos.

- **Doble clic en `ABRIR_MESA.bat`**: arranca el servidor y abre el navegador en http://127.0.0.1:8765.
- **`INICIAR_MESA_FONDO.ps1`**: lo arranca en segundo plano, fuera de la terminal que lo lanza (si esa terminal se cierra, la mesa sigue viva). Es la forma usada con Claude.
- **`CERRAR_MESA.ps1`**: cierra el servidor que escucha en el puerto 8765 (solo si es la mesa; si no, no lo toca). Hace falta cerrarlo antes de cambiar el código del servidor.
- **`REINICIAR_MESA.ps1`**: cierra y arranca.
- A mano: `python ..\..\..\herramientas\artefactos\mesa_de_prompts\servidor_local.py --proyecto . [--puerto 8765] [--no-abrir]`.

Estos scripts están en `plantilla_proyecto/` para copiarlos a un proyecto nuevo (ver `05_INSTALAR_EN_OTRA_PC.md`).

## Qué hay en disco

```
trabajo/videos/<Vxx>/
  _mesa_local/
    items/        una tarjeta por fichero (V_T21.json, B_T61.json, …)
    config/       aditivos.json, fases.json, personajes.json, escenas.json, proyecto.json, uniones.json
    media/        imágenes y clips que viven dentro de la mesa (res/…)
    seed_video/   specs de las tomas de vídeo (T##.json) antes de sembrarlas
  REF/            el vídeo de referencia
  CLIPS/          orig/ (cortes), tira/ (6 fotogramas), mapa/ (mapas, checklist, línea de tiempo)
  STILLS/         finales/ (último fotograma de cada corte), inicios/
  CAST/ ENV/      referencias de personajes y escenarios
  TOMAS/          APROBADAS/ (frames iniciales aprobados), A/ B/ … (versiones)
  TAKES/          clips generados (T21_v1.mp4 …) y _jobs/
  TAKES_1080/     clips escalados con Nomos
  APROBADOS_1080/ la entrega para montaje: V565_T01.mp4 …
  AUDIO_VOZ/ VOICE/   referencias de voz
```

El servidor lee cada tarjeta del disco; Claude edita los `.json` (o usa `mesa_local.py`) y **la página se refresca sola**. Los medios se sirven por rutas relativas al
proyecto o a `_mesa_local/media`.

## Las fases (el menú)

1. Retratos selfie · 2. Hojas de personaje · 3. Voces · 4. Escenarios · 5. Paquete del producto · 6. Tomas: swap de personaje · 7. B-roll · **8. Tomas de vídeo (Omni / Flow)** ·
8b. Frames finales · Pruebas (fuera del flujo).

No es una escalera: «el orden lo manda el proyecto». Si hace falta el b-roll antes que las escenas, se hace el b-roll.

## La tarjeta de vídeo (fase 8)

Cada toma es una tarjeta con estos campos principales:

- **Identidad y datos del original**: `titulo`, `subtitulo`, `rango` (tiempos del corte), `clip_original` (con audio), `tira`, `frame_inicial`, `final_orig`, `original_texto`, `dialogo` (nuestra línea).
- **Plan**: `modelo`, `formato`, `complejidad`, `duracion`, `ruta` (api360 / api720 / flow720) y `ruta_motivo`, `modo_frames`.
- **Interpretación de Claude** (`interpretacion`): quién habla, emoción, miradas, manos, cámara, cómo empieza y cómo acaba; más `riesgos` y `correcciones`.
- **El prompt**: `prompt_es` (en español), `consideraciones` y `aditivos` (en pantalla, «Extras»). El prompt final enviado es `prompt_es` + `Consideraciones: …` + una línea por extra activo: los marcados a mano y los que se añaden solos en esa fase (`aditivos_meta.py`).
- **Referencias** (`refs`): hasta 6 imágenes, la primera es siempre el frame inicial.
- **Resultados** (`resultados`): una entrada por clip generado (ruta, versión, estado, nota del QC automático, coste, vía api/seedance/flow).
- **Estado**: `pendiente`, `aprobado` (prompt aprobado) o `corregir`; más `gen_estado` (generando/ok/error). La página muestra la **etapa** de cada toma: prompt aprobado pero falta clip → clip pendiente → clip aprobado → escalado.

## Lo que se puede hacer en la página

- **Editar y aprobar el prompt**. Hasta que no se aprueba, no se genera.
- **Ver cada resultado al lado del original**: un solo play, ±1 fotograma, velocidad, audio, pantalla completa de los dos o solo de la generación al 100 %.
- **Aprobar o corregir** cada resultado, con nota. Un resultado aprobado se copia y escala solo a `APROBADOS_1080/` **si el interruptor «Escalado auto» de la barra está encendido**. Apagado (se usa cuando se trabaja con Claude, que ocupa la VRAM): al aprobar no se escala nada y el botón **«Escalar todos»** los escala a todos en secuencia, uno detrás de otro, cuando la GPU esté libre.
- **Subir un clip hecho a mano en Flow** (se guarda sin recomprimir y entra ya aprobado).
- **«Pedir a Claude»**: deja un pedido (Seedance u Omni) que Claude lista con `pedidos.py` cuando Anton dice «genera los pedidos».
- **Cabecera**: «GASTO TOTAL ≈ $… (Omni · Seedance) · Flow N créditos · Omni hoy N peticiones». Solo informa; no bloquea nada.
- **Mapa de planos (imagen)**: un botón genera una sola imagen con todos los planos (original | frame aprobado, tiempos, tipo y frase) para enseñar a un jefe.
- **«Pedir frame final»** en una escena compleja: crea una tarjeta en la fase 8b.

## Tarjetas de prueba

Las tarjetas de experimento (T21 b, c, d, e, f) llevan un `id` que **no** casa con `V_T\d+` (por ejemplo `V_T21B`): así `aprobados.py` no las toma por la toma oficial y
no pisa `V565_T21.mp4`. Esto es deliberado.

## Datos útiles del servidor

- Puerto 8765, solo en 127.0.0.1 (nada sale de la PC).
- Rutas internas: `/api/state` (todo), `/api/doc/<ruta>` (leer y guardar una tarjeta), `/api/subir` (subir un clip), `/api/mapa-imagen` (mapa de planos), `/api/escalado` (interruptor del escalado automático), `/api/escalar-todos` (escalar en secuencia).
- Cuando se guarda una tarjeta con un resultado aprobado, el servidor llama a `aprobados.py` para escalar y copiar a `APROBADOS_1080/` — **salvo que el interruptor «Escalado auto» esté apagado** (`~/.mesa_prompts/escalado.json`, es de la PC, no del proyecto). Con él apagado, el botón «Escalar todos» de la barra lanza `aprobados.escalar_todos`: repasa las tarjetas en orden de la secuencia, UNA DETRAS DE OTRA, y salta lo que ya está hecho. Va contando en `_mesa_local/escalada_estado.json` y la barra lo muestra.
