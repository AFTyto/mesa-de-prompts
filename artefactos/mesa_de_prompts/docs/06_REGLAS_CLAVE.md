# 06 · Reglas clave

Resumen de las reglas esenciales. La versión completa y fechada está en `REGLAS_PROMPT_OMNI.md` (cómo se escribe cada prompt, con el registro de correcciones), `FLUJO_MESA.md` (la norma del flujo) y en
`anexo_reglas/` (las notas de memoria de Claude, una por tema, con su porqué). **Cuando dos notas chocan, manda la más reciente.**

## Flujo y gasto
1. **La mesa es local.** Nunca un artefacto de claude.ai. (`regla-mesa-de-prompts-siempre-local`)
2. **Orden fijo por fase**: Claude siembra con su prompt → Anton aprueba el prompt → «lanza» → se genera → Anton aprueba cada resultado → retoques sobre lo aprobado. El orden de las fases lo manda el proyecto.
3. **Una tirada por toma.** Una corrección = versión nueva. Si Omni bloquea por moderación, no se cobra y se reintenta.
4. **Sin lanzador automático**: Claude genera a mano con `generar_tomas.py`. (`regla-sin-lanzador-automatico`)
5. **Sin topes de gasto**, pero el coste estimado se dice antes de lanzar y el total se ve en la cabecera. Informe de costes con la plantilla fija. (`regla-resumen-de-costo`)
6. **Nada se commitea ni se toca el README del repo** por la mesa. Las herramientas propias van a `herramientas/<área>/`, sin rutas fijas. (`regla-herramientas-en-repo`)

## Motores y entrega
7. **Imágenes: Nano Banana 2.1** (API de Gemini). Para cambiar personajes del fotograma original rinde mejor que NB Pro. (`swap-personajes-nb21-mejor-que-pro`)
8. **Vídeo: Omni 1.2 Flash por API a 360p**; al aprobar, escalado a 1080 con **2xNomosUni + lanczos** (ComfyUI «upscale basic»). SeedVR2, Minimax H3 y Wan low-ram se probaron y descartaron. (`regla-escalado-nomos-upscale-basic`, `escalado-wan-lowram-descartado`)
9. **Planos complejos o bloqueados**: Seedance 2.5 Pro (Magnific) + voice changer de ElevenLabs. **Producto**: Flow, a mano. (`norma-planos-complejos-seedance`) Nota: en V561 el voice changer sobre Omni no gustó; en V565 sobre Seedance sí. Depende del caso.
10. **Los paquetes de producto ya se generan a 1080 y no se reescalan.** (`regla-no-reescalar-paquetes-1080`)
11. **Aprobados**: se copian y escalan solos a `APROBADOS_1080/<Vxx>_T##.mp4`; tomas extra `-ext1`; nada se borra, lo viejo va a `_retirados/`. (`regla-aprobados-1080-automatico`) **El escalado automático es un interruptor de la barra (`Escalado auto`): apagado, al aprobar no se escala y se lanza con «Escalar todos», en secuencia** (así se trabaja cuando Claude ocupa la VRAM).
12. **Los cortes los confirma una persona con su editor**, no la detección automática, que es solo una ayuda. Anton lo hace con el **MCP de Premiere** (opcional y personal); los demás pueden usar CapCut u otro programa. (`regla-cortes-los-de-premiere`, regla personal de Anton)

## Cómo se escribe un prompt
13. **Estructura fija** (resumen, duración, referencias, personajes, lugar y anclajes, objetos, guion de eventos, miradas, cámara, emoción, voces, sonido, consistencia). Ver `03_METODO_DE_PROMPTS.md`.
14. **Respetar siempre el acting del original** y escribir sus acciones físicas; si no están en el prompt, Omni no las hace. (`regla-acting-prompt-omni-v565`, `regla-acting-y-voces-omni`)
15. **Actuar mientras se habla**; el diálogo empieza en el segundo 0 y la toma acaba con la última frase (≤ 1 s de aire como pauta). (`regla-actuar-mientras-se-habla-y-emocion-constante`)
16. **La frase que cruza dos tomas va completa en ambas**, con el mismo ritmo y emoción. (`regla-frases-compartidas-y-miradas-v565`)
17. **Izquierda y derecha son las del plano.** (`regla-izquierda-derecha-del-plano`)
18. **Mirada natural**: al frente, a los objetos y a las acciones; nadie mira al lente salvo decisión por toma; no se sostiene la mirada fija en el otro. (`regla-mirada-natural-secundarios`, `regla-nunca-mirar-a-camara`)
19. **Las pausas se miden de fin de palabra a inicio de la siguiente.** La pausa pedida no siempre se cumple; con una acción de objeto en la primera frase sale más larga.
20. **Las voces en off no se generan «en off»**: el hablante mira a cámara y en edición solo se usa el audio. (`regla-voz-en-off-mirando-a-camara`)
21. **Para copiar un movimiento**: entender el acting y, si hace falta, usar frames de pose; si no sale, pedir ayuda a Anton. (`regla-copiar-movimientos-con-frames-de-pose`)

## Objetos y contactos
22. **Receta completa** (T21 f, 10/10): frame anterior a la acción + micropasos de contacto + lugar exacto en el plano + orientación del objeto + **oclusión** copiada del original. Ante un contacto delicado, mirar cómo lo resuelve el original. (`receta-interaccion-objetos-omni`)
23. **Plan B**: si la acción falla del todo, frame posterior y no pedirla. (`regla-accion-objeto-frame-posterior`)
24. **Paquete en mano**: tamaño real, enfoque de su entorno. **Producto**: quitar todos los paquetes y describir dónde va cada uno. (`regla-paquete-en-mano-escala-y-enfoque`, `regla-producto-quitar-y-describir-colocacion`)

## Imagen y color
25. **El color se iguala en dos pasos** (cada plano a su original; luego entre vecinos) y la referencia es el fotograma original. Paso fijo tras las imágenes de escena. (`regla-color-entre-planos`, `color-dos-pasos-y-referencia-original`)

## Subtítulos y montaje
26. **Siempre en minúsculas** (mayúscula tras punto y en nombres propios), segmentados por sentido, con el conector junto a la frase que introduce. (`regla-subtitulos-minusculas`, `regla-segmentacion-subtitulos-por-sentido`, `regla-subtitulos-conectores`)
27. **La transcripción de Premiere no es fuente de verdad**: comparar con el guion palabra por palabra. (`regla-nunca-fiarse-transcripcion-premiere`)
28. **Música y sonido los pone Anton.** Si lo pide, se separa la música del original.

## Medición y método
29. **Una variable cada vez**, y diff párrafo a párrafo contra el prompt que funcionó. Un flujo nuevo no se corrige con el prompt anterior: se juzga por su resultado.
30. **No fiarse de la confianza del modelo local**: verificar manos y objetos con el ojo; preguntar siempre por la oclusión.
31. **Artefactos con imágenes o vídeos**: botón de pantalla completa en cada uno y sin comprimir. (`regla-artefactos-pantalla-completa`)
32. **Claves**: nunca en el chat, en URLs ni en ficheros; se leen de `.env` o variables de usuario al usarlas.

## Conflictos conocidos entre notas
- `estandar-prompt-flow-omni` (V462) pedía prompts cortos en inglés para Flow; el estándar actual de la mesa es el prompt largo estructurado en español para Omni por API.
- `flujo-mesa-de-prompts-anton` habla de «artefacto»; la norma vigente es la mesa local (`norma-flujo-mesa-anton`).
- `regla-accion-objeto-frame-posterior` era la receta por defecto; desde T21 f lo es `receta-interaccion-objetos-omni`.
