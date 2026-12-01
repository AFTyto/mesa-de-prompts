# La mesa de prompts: guía para entender, usar y llevar a otra PC

Estado: v0.1.0 (1 dic 2026). Esta carpeta es un repo de git propio que se instala con `python herramientas/mesa.py instalar` y se actualiza con `actualizar` (ver `INSTALAR.md`).

## Qué es, en una frase

Un sistema para producir **tomas de vídeo con IA** (anuncios tipo «IA Drama») que clonan un vídeo de referencia, donde lo importante es **cómo se escribe cada
prompt**: no se «prueba hasta que salga», se **entiende primero lo que pasa en el original** (con medidas) y se traduce a un prompt largo, concreto y comprobable.

Tiene cuatro piezas que trabajan juntas:

1. **La mesa**: una página local (http://127.0.0.1:8765) con una tarjeta por pieza. Ahí se ve el original, el prompt, los resultados y se aprueba o corrige.
2. **Las herramientas**: unos 120 scripts de Python (cortes, mapas, generación, QC de audio, escalado, color, mirada…), todos con su docstring de uso.
3. **El método de prompts**: cómo se obtienen prompts profundos (mapa de acciones → checklist → línea de tiempo medida → prompt con estructura fija → iteración).
4. **Las reglas**: lo aprendido, con fecha y porqué (registro de correcciones + anexo con las notas de memoria de Claude).

Quién hace qué: **Anton** decide, aprueba y mira (su ojo sobre el original y sobre cada clip es insustituible); **Claude** opera: mira los mapas, escribe checklists
y prompts, lanza las generaciones y mide los resultados.

## Qué es estable, qué es de prueba y qué es opcional

Esta distinción es importante para no confundir el método con las herramientas que se usaron para probarlo.

- **Estable (no depende de ningún proveedor)**: el **método de prompts** (mapa de acciones → checklist → medidas → prompt con estructura fija → iteración con el ojo del director), la estructura del prompt, las recetas
  (objetos, oclusión, miradas, pausas), las reglas y la mesa. Los motores de generación son servicios externos (Omni, Seedance, Nano Banana, ElevenLabs) y cambian con sus versiones.
- **Fuera de la v0.1.0: el análisis con modelos locales.** (Qwen3-VL/Whisper; ya no vienen, el criterio lo ponen Claude y el director). Antes era: Los modelos Qwen3-VL (con llama.cpp) y Whisper que corren en la PC de Anton son **un banco de pruebas local para mejorar el flujo**, no un requisito. En el futuro
  o en otras PC se puede usar **Ollama con su API**, otros servidores locales con API compatible con OpenAI, o **proveedores de API en la nube que sirvan Qwen3-VL u otro modelo de visión**. Hoy los scripts solo
  hablan con `llama-server`: usar otro proveedor necesita un modo `--api-url` que **todavía no está implementado ni probado**. Ver `03_METODO_DE_PROMPTS.md` (capa C) y `09_CONSIDERACIONES_PARA_PRESENTAR.md`.
- **Opcional y personal de Anton: el MCP de Premiere.** Anton lo usa para **confirmar el número de planos** del original. No es necesario para los demás: pueden seguir con **CapCut** o el programa de edición
  que usen. Lo único que la mesa necesita es la lista de tiempos donde empieza cada plano (ver `02_FLUJO_DE_TRABAJO.md`, paso 2).

## Qué leer según lo que quieras

- **Quiero usar la mesa hoy** → `01_LA_MESA.md`, luego `02_FLUJO_DE_TRABAJO.md`.
- **Quiero entender cómo salen prompts tan buenos** → `03_METODO_DE_PROMPTS.md` (el corazón), luego `07_CASO_T21.md` (el ejemplo real, de 7 a 10).
- **Quiero saber qué hace cada herramienta** → `04_HERRAMIENTAS.md` (mapa por propósito) y `referencia_herramientas.md` (todas, con su uso, generada de los docstrings).
- **Quiero instalarlo en otra PC** → `05_INSTALAR_EN_OTRA_PC.md` (incluye el empaquetador y la plantilla de proyecto).
- **Algo falla** → `08_PROBLEMAS_COMUNES.md`.
- **Voy a presentarlo a alguien** → `09_CONSIDERACIONES_PARA_PRESENTAR.md` (alcance, límites, legal, qué decir y qué no).
- **Quiero las reglas** → `06_REGLAS_CLAVE.md` (las esenciales) y `anexo_reglas/` (las notas completas).
- **Quiero ver ejemplos reales** → `ejemplos/` (un prompt de 10/10, un checklist, una línea de tiempo y los mapas de imagen).

## Glosario

- **Toma (T##)**: un corte del vídeo original; se clona con un clip generado. Las tomas extra se llaman `T08-ext1`.
- **Tarjeta**: la ficha de una pieza en la mesa (un `.json` en `_mesa_local/items/`). Las de vídeo son `V_T##`.
- **Fase**: bloque de trabajo de la mesa (retratos, hojas, voces, escenarios, paquete, swap, b-roll, vídeo, frames finales, pruebas). Son un menú, no una escalera.
- **Frame inicial**: la imagen aprobada desde la que arranca el clip (la imagen 1 de las referencias).
- **Omni / Seedance / Flow**: motores de vídeo. Omni 1.2 Flash por API a 360p (por defecto); Seedance 2.5 Pro por Magnific (planos complejos o bloqueados); Flow (producto, a mano).
- **Nomos**: el escalador portable (2xNomosUni + lanczos, ONNX, sin ComfyUI) que lleva los clips aprobados de 360p a 1080p.
- **Mapa de acciones**: una imagen con un fotograma cada 0,5 s (o menos) y su segundo, para entender la acción sin gastar tokens en muchas imágenes.
- **Checklist**: las preguntas SI/NO y las regiones donde mirar de cerca, que Claude escribe tras ver el mapa.
- **Línea de tiempo**: lo que devuelve el sistema local (eventos con intervalo e incertidumbre, cámara, audio, quién habla, dudas).
- **Oclusión**: cuando algo queda tapado por otro personaje u objeto; el original la usa para esconder contactos difíciles, y el prompt la copia.

## Convenciones que se aplican siempre

- **Izquierda y derecha son SIEMPRE las del plano** (la izquierda es el borde izquierdo de la imagen, píxel 0; la derecha, el 1080), nunca las del personaje.
- **Las pausas se miden de FIN de palabra a INICIO de la siguiente**, nunca de inicio a inicio.
- **Una tirada por toma**; sin topes de gasto, pero el coste estimado se dice siempre antes de lanzar y el gasto total se ve en la cabecera de la mesa.
- **El prompt se aprueba en la mesa antes de generar** («lanza» lo dice Anton); después, Anton aprueba cada resultado.
- **Las claves nunca van en el chat ni en ficheros**: se leen de `.env` o de variables de usuario de Windows en el momento de usarlas.
- **Nada se borra**: lo retirado va a `_retirados/`, los respaldos a `T##_anterior_<motivo>`.
