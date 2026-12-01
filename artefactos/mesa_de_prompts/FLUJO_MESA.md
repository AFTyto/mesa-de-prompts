# Flujo de la mesa de prompts — norma de Anton (LOCAL, nunca se commitea)

Fijada el 25 nov 2026 tras cerrar V565 («No me esperes despierto»). Es un flujo PERSONAL de Anton: no es del equipo ni del repo de Lino. **Nada de esto se commitea jamás**
ni se toca `README.md` / `.claude/rules/` por ello; lo que podría interesar al equipo (dosis, «panza»/«barriga», frases compartidas…) se le PROPONE a Lino aparte.
Complementa a `REGLAS_PROMPT_OMNI.md` (cómo se escribe cada prompt) y a `LEEME.md` (qué hace la página).

## 1. Qué es la mesa
- Página local (`ABRIR_MESA.bat` / `INICIAR_MESA_FONDO.ps1`, http://127.0.0.1:8765) con tarjetas por pieza; datos en `<proyecto>/_mesa_local/`. Nunca un artefacto de claude.ai.
- Claude siembra tarjetas con su prompt; Anton edita y aprueba el prompt; Claude genera; Anton aprueba cada resultado; retoques sobre lo aprobado.

## 2. Orden de trabajo
- **El orden lo manda el proyecto, no una lista fija.** Si hace falta el b-roll antes que las escenas, se hace el b-roll. Las fases (retratos, hojas, voces, escenarios, frames, b-roll, vídeo, frame final) son un menú, no una escalera.
- Los frames aprobados originales no se tiran: `TOMAS/APROBADAS/T##.png`, y los respaldos `T##_anterior_<motivo>.png` (y las imágenes originales en `_mesa_local/media/res/`).

## 3. Motores (lista aprobada)
- **Imágenes:** Nano Banana 2.1 (API Gemini).
- **Vídeo por defecto:** Omni 1.2 Flash por API a 360p; al aprobar, escalado a 1080 con ComfyUI «upscale basic» (2xNomosUni + lanczos). No se regenera a 720.
- **Planos complejos o bloqueados por moderación:** Seedance 2.5 Pro por Magnific (720p) con el frame aprobado original + rostros y hojas, y después voice changer de ElevenLabs (ver `REGLAS_PROMPT_OMNI.md` §9).
- **Tomas con producto (paquete):** Flow, las hace Anton a mano y sube el MP4 en el panel de la tarjeta.
- **Caso extremo:** flujo local de ComfyUI.
- Botón «Pedir a Claude» en cada tarjeta de vídeo (Seedance u Omni): deja el pedido; Anton dice «genera los pedidos»; `pedidos.py` los lista.

## 4. Gasto
- **Sin topes.** No se limita ni se bloquea nada por gasto o por número de peticiones. Solo se INFORMA: la cabecera de la mesa muestra «GASTO TOTAL ≈ $… (Omni · Seedance) · Flow N créditos · Omni hoy N peticiones».
- Claude sigue diciendo el coste estimado de lo que lanza (Seedance ≈ $0,55/s a 720p estimado, $0,97/s a 1080p medido). Lo que la API no devuelve se estima y se dice.
- Las imágenes (Nano Banana) no se suman en la cabecera: se estiman aparte en el informe de costes.

## 5. Intentos
- **Una tirada por toma.** Nada de A/B dobles. Si Omni bloquea por moderación, el bloqueo no se cobra y se reintenta; una vez que sale un clip, no se regenera hasta que Anton vea el acting.
- Una corrección de Anton = versión nueva del prompt (y del clip), y lo que aporte información se añade al registro de `REGLAS_PROMPT_OMNI.md`.

## 6. Aprobados y entrega
- Un clip aprobado (o subido desde Flow, que entra aprobado) se escala y se entrega solo a `APROBADOS_1080/<Vxx>_T##.mov` en **ProRes** (desde el 30 nov 2026, automatico, sin decidir nada: todo fotograma clave, 10 bits 4:2:2, audio PCM; perfil segun la duracion para controlar el peso: hasta 8 s HQ ~22 MB/s, hasta 12 s 422 ~15 MB/s, mas de 12 s LT ~10 MB/s; maximo ~180 MB por clip). `TAKES_1080/` guarda el escalado en mp4. Los `.mp4` antiguos ya recodificados se respetan mientras esten al dia; con eso basta como entrega para montaje (no se sube a Drive ni se hace proyecto de Premiere salvo que Anton lo pida).
- **Tomas extra** (elipsis, contraplanos): se nombran con `-ext1`, `-ext2`… tras el número de la toma a la que siguen: `V565_T08-ext1.mp4`. Un mismo clip puede servir a varias elipsis (`titulo_alias`: T09-ext1 es el mismo clip). Nunca se numeran después de la última toma.
- Si cambia la versión aprobada, la anterior pasa a `APROBADOS_1080/_retirados/`; nada se borra.

## 7. Voces
- Las referencias de voz (p. ej. `AUDIO_VOZ/gerardo_ref_15s.wav`) se usan para un vídeo; no hace falta guardarlas ni catalogarlas, pero **no se borran**: se dejan donde están.
- Voice changer de ElevenLabs lo hace Anton con su cuenta.

## 8. Subtítulos, música y sonido
- **Subtítulos:** el estilo se elige en base al del vídeo original. Se segmentan por sentido (`conocimiento/formacion/SEGMENTACION-SUBTITULOS.md`) y se pasa `herramientas/premiere/comprobar_segmentacion_srt.py` antes de entregar.
- **Música y sonido:** los pone Anton en el montaje. Si lo pide, Claude separa la música del original (`herramientas/audio/separar_musica.py`) para que Anton elija la suya sobre esa base.

## 9. Informe de costes
- Siempre con la plantilla fija (memoria `regla-resumen-de-costo`): título en negrita «Coste de V<n>: ≈ $<total> (estimado, a tarifa publicada)» y una viñeta por rubro (imágenes, clips por API, otros generadores como Seedance/Flow, voces/STT en créditos, local $0), cerrando con dónde está el dato real.

## 10. Herramientas
- Toda herramienta propia en `herramientas/<área>/`, sin rutas fijas, con docstring de uso; los scripts de un solo lote en `herramientas/_archivo/<proyecto>/`. Nunca se toca `herramientas/README.md` por esto.
- Node no está instalado (Anton autorizó instalarlo cuando haga falta); mientras tanto las llamadas a Magnific van en Python.

## 11. Entender la acción antes de escribir el prompt (28 nov 2026)
- Antes de redactar el prompt de una toma, Claude saca el **mapa de acciones** del corte original y lo mira: `mapa_acciones.py T21` (desde la carpeta del proyecto) deja `CLIPS/mapa/T21_mapa1.jpg`, una sola imagen con un fotograma cada 0,5 s y su segundo (18 por hoja; si el corte es largo, más hojas). Una imagen cuesta mucho menos que fotogramas sueltos y no hay saltos grandes entre ellos.
- Para una acción rápida o difícil: zoom con `--ini 2 --fin 5 --paso 0.2`. Con `--palabras` añade las palabras que suenan en cada instante (STT de ElevenLabs, céntimos, se guarda en caché).
- La tira de 6 fotogramas de la tarjeta (`CLIPS/tira/`) sigue siendo para que Anton vea la toma de un vistazo; el mapa es para que Claude entienda qué pasa.
- **Ficha automática (borrador):** `describir_toma.py T21` (desde la carpeta del proyecto) abre un llama-server local con Qwen3-VL 8B Q4_K_M, le pasa los fotogramas del corte (uno cada 0,5 s, con su segundo) y guarda `CLIPS/mapa/T21.ficha.txt` (tramos de ≤1,5 s con personajes, acción, mirada, emoción y cámara, más RESUMEN y DUDAS); lo cierra al terminar. ~17 s por toma en la 3090. Modelo y llama.cpp son PROPIOS de este flujo, en `trabajo/_tools/` (fuera de git), independientes de los modelos que Anton usa para otras cosas. Con `--palabras` añade el audio.
- **Orden de trabajo por toma difícil:** 1) Claude mira el mapa de acciones y hace su propio análisis; 2) se genera la ficha; 3) Claude contrasta las dos y pregunta a Anton lo que no cuadre o lo que la ficha deja en DUDAS; 4) con eso se escribe el prompt.
- **Fiabilidad medida (T21, 28 nov 2026):** acierta personajes, ropa, tiempos y acciones gruesas (coger y soltar la pesa, caminar); falla en mirada (repite la misma en todos los tramos), movimiento de cámara (dice «fija» cuando sigue a los personajes) y detalle de manos. Por eso es borrador: mirada, cámara y manos las verifica Claude con el mapa.
- **Lo medido con el Qwen3-VL 32B Q4_K_M (28 nov 2026, T21):** (1) NO forzar `-ngl 99` con el 32B en la 3090: llena la VRAM, Windows vuelca a memoria compartida y el prefill cae a ~80 tok/s; sin forzarlo (llama.cpp ajusta) va a ~700 tok/s. Con `--kv8` y contexto 8-16K cabe. (2) Poner la IMAGEN PRIMERO en el mensaje: las preguntas siguientes sobre el mismo fotograma reutilizan el prefill (6 preguntas cerradas por fotograma en 1,7 s). (3) Preguntas cerradas (letra o SI/NO) son ~10x más rápidas que describir en abierto, pero la confianza (logprobs) NO detecta los errores sutiles: confunde la mano sobre un rack de pesas con «tocar el cuerpo de la mujer» con confianza 1,00 y no sabe hacia dónde mira cuando mira a un objeto. (4) Lo fiable: boca (quién habla), gestos, caminar, mirada gruesa, cámara (código) y audio (dos transcripciones). (5) El recorte por caja falló: el modelo localizó la otra mano. (6) Inferir por estados (antes con pesa, después sin pesa, mano sobre el rack en medio) llega a la conclusión correcta («deja la pesa en el rack») pero el instante sale con ~1 s de error.
- **Modo checklist (montado el 28 nov 2026):** `checklist_toma.py T21` (desde la carpeta del proyecto). Claude mira el mapa y escribe `CLIPS/mapa/T21.checklist.json` (preguntas SI/NO, regiones aproximadas donde mirar de cerca, personajes); el script las responde en todos los fotogramas con el 32B (3 formulaciones por pregunta, una invertida; recortes a resolución nativa de la región), pasa lo mismo por el 8B como segunda opinión, ajusta UN cambio de estado con intervalo, mide la energía de movimiento de la región y la cámara, une las dos transcripciones y genera `CLIPS/mapa/T21.timeline.txt` + tiras densas de lo incierto. T21: 158 s en total (32B 2 min + 8B). Útil: instante de soltar la pesa (1,1 s, intervalo 0,75-1,5, certeza alta), mano quieta en el rack 0,75-2,5 s, gesto 2,75-3,5 s, cámara fija hasta 2,5 s, mirada de ella cambia a 4,0 s. Fallos conocidos: `anda_*` y la boca de quien habla (se decide con el audio, no con la boca); los intervalos inciertos se fusionan en uno enorme (mejorar: por pregunta y con tope); ya marca las pausas del audio (silencio de fin de palabra a inicio de la siguiente, > 0,25 s; ojo: medir siempre fin->inicio, no inicio->inicio), dice la dirección de la cámara en términos del plano (izquierda = borde izquierdo de la imagen, píxel 0) y no fusiona los intervalos inciertos en uno enorme (tope 1,6 s); aún falta la hipótesis «la imagen se mueve pero ellos mantienen su sitio = caminan con la cámara».
- **Preguntas que NUNCA deben faltar en un checklist con objetos o gestos delicados (28 nov):** (a) «¿la mano o el objeto queda tapado, total o parcialmente, por otro personaje u objeto?» (el original de T21 deja la pesa DETRÁS de la actriz para ocultar el apoyo; el sistema lo había señalado como «la mano toca a la mujer» y lo descarté por error); (b) la orientación del objeto en su sitio final (las mancuernas van acostadas; Omni intentaba dejarla de pie y «desaparecía»). Si el original usa un recurso de ocultación, el prompt lo copia.
- **T21 b (28 nov):** tarjeta de prueba `V_T21B` en la mesa, con el prompt escrito solo desde esa línea de tiempo y las reglas de Omni, para comparar con el prompt aprobado de T21.

## VO (voz en off): pestaña «9 · VO», siempre a cámara (regla de Anton, 30 nov 2026)
- Las frases de **voz en off** del guion NO se generan dentro de la toma de otro plano ni como audio «en off»: tienen **su propia pestaña VO** en la mesa, con una tarjeta por frase (`V_T##_VO`).
- Se generan con **el personaje hablando a cámara** (mismo fotograma inicial, refs y voz de sus tomas) para **conservar el timbre**. Excepción a «nunca mirar a cámara». En edición se usa solo el audio.
- Flujo normal: Claude siembra las tarjetas (`sembrar_vo.py --plan _mesa_local/config/vo_plan.json`), Anton aprueba el prompt, dice «lanza», Anton aprueba el resultado.
- Al aprobar, el clip va a `APROBADOS_1080/<Vxx>_T##_VO.mp4` junto a las demás tomas: **el número es el de la toma DETRÁS de la cual va esa VO**.
- Antes de dar un VO por hecho, comprobar que cada frase de voz en off está de verdad en un clip (T26 decía «Casi todo el mundo los tiene» y la frase en off no estaba en ningún sitio).

## Novedades de la mesa (30 nov 2026)

- **Contador de tiempo:** el chip «⏱» de la cabecera suma (estimado) el tiempo en que estas activo por fase y por toma; el panel suma todas las mesas. Datos en `<proyecto>/_mesa_local/tiempos.json`.
- **Aviso «Escalando…»:** mientras un clip aprobado se escala o se convierte a ProRes, su tarjeta lo dice (campo `escalando`); el desplegable de proyectos marca «⏳ n escalando» y pide confirmacion si cambias de proyecto con clips en proceso (siguen en segundo plano y se guardan igual).
- **Variantes (uso puntual, NO es la norma de la mesa):** una variante (V_T21F, V_T05B...) es solo una tarjeta de experimentacion para probar otro prompt; el flujo normal sigue siendo v1, v2... en la tarjeta real de la toma. Las variantes no se sincronizan solas con `APROBADOS_1080`. Si una prueba puntual gusta, el boton «Usar como la toma T##» de la variante aprobada la anade como version aprobada de la tarjeta real.
- **Verificacion de VO:** `python <repo>/herramientas/artefactos/mesa_de_prompts/sembrar_vo.py --verificar` (desde la carpeta del proyecto) comprueba que cada frase «(voz en off)» del `guion_texto.txt` esta en alguna tarjeta; se ejecuta tambien al acabar de sembrar VO.
- **Guion completo (transcripcion automatica):** cada clip con dialogo se transcribe solo con tiempos por palabra y se compara con lo que debia decir: en el resultado sale «Diálogo completo ✓» o las frases que faltan (las que SOBRAN, alucinaciones despues de la frase, se muestran y se ignoran; un clip mudo no se marca como fallo). El chip **«Guion»** de la cabecera compara TODAS las frases de `guion_texto.txt` con los clips aprobados: si dice «Guion completo ✓» se puede pasar a montaje; si faltan frases, se resuelven desde la mesa antes. Es solo el audio: el acting, la mirada y la voz siguen siendo del director. `transcribir_tomas.py --informe` da lo mismo por terminal.
- **Criterios aprendidos:** `aprender_criterios.py` genera `criterios_aprendidos.md`. Con 139 clips (V565 y V623) los rasgos del audio no predicen si Anton aprueba (AUC 0,32), asi que no hay nota por toma; si sirven los motivos de sus correcciones (emocion constante e intensidad, accion mientras habla, ritmo, continuidad/frame, audio alucinado al final) para escribir mejores prompts.

