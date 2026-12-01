# 09 · Consideraciones antes de presentar esto

Lista de cosas a decidir o a decir con cuidado antes de enseñar la mesa y su método a otras personas (equipo, jefes, otras PC). Está ordenada de lo más importante a lo menos.
Escrita el 28 nov 2026; se actualiza cuando se resuelva cada punto.

## 1. Qué se presenta exactamente
- Se presenta un **método** (cómo se obtienen prompts profundos) y una **mesa** para aplicarlo. El análisis con modelos locales es **un banco de pruebas** para mejorar el flujo, no el producto.
- Tres niveles, dichos en voz alta: **estable** (método, estructura, recetas, reglas, mesa), **de prueba** (modelos locales Qwen3-VL y Whisper en llama.cpp) y **opcional/personal** (el MCP de Premiere de Anton).
- Los **motores de generación** (Omni, Seedance, Nano Banana, ElevenLabs) son servicios de terceros: las recetas están ajustadas a cómo se comportan hoy.

## 2. Evidencia: lo que se ha demostrado y lo que no
- **Un solo caso** (T21) con valoraciones **subjetivas** de Anton (6 → 7 → 8+ → 7+ → 10). No hay prueba ciega, y quien escribió los prompts ya había visto los fotogramas.
- **No hay línea base medida**: no tenemos registrados cuántas rondas, cuánto dinero ni cuánto tiempo costaron las tomas antes del flujo nuevo. Sin eso, «más rápido» o «más barato» no se puede afirmar; sí se puede
  afirmar el resultado de T21 y su coste (6 tiradas, ≈ $1,38 en Omni, 158 s de análisis local).
- **Qué parte es del sistema y cuál del director**: las dos claves finales (mancuerna acostada, taparla con la actriz) las vio Anton. El método funciona como **conversación** entre el sistema (cuándo y cuánto), Claude
  (prompt y medida) y el director (el ojo sobre el original). Presentarlo como «una IA que hace los prompts» sería falso.
- **Recomendación antes del PDF**: validar con 2-3 tomas más que ya necesitaron varias correcciones (T35, T42, T44) y medir en cada una: tiradas hasta aprobar, coste, tiempo y nota de Anton con una rúbrica fija.
  Rúbrica sugerida (1-10 cada una): acting, naturalidad de miradas, continuidad con el original, realismo con objetos, audio (frase completa, pausas, voz).
- Presentar también **lo que falla** con la misma claridad que lo que funciona (sección «Límites», ver §7).

## 3. Proveedor de análisis: qué hay que resolver
- El análisis local se escribió contra `llama-server`. Para **otras PC** hace falta un modo **`--api-url`** (servidor externo) que **todavía no existe**. Opciones: Ollama con API, otros servidores locales con API compatible con OpenAI,
  o proveedores de API en la nube que sirvan Qwen3-VL.
- Lo que el proveedor debe ofrecer: **imagen en el chat**, respuestas SI/NO rápidas y, para la probabilidad, **`logprobs`** (si no los da, se aproxima votando varias respuestas).
- **Coste en la nube**: el análisis de una toma de 6 s son **cientos de llamadas con imagen**; calcular el coste real con el proveedor elegido antes de prometer nada. En local es 0 € pero necesita GPU.
- **Privacidad y moderación**: en la nube se enviarían fotogramas de **anuncios originales de terceros** y de nuestros personajes; y algunos proveedores moderan escenas íntimas (por esa razón se probó local).
- **Velocidad**: en la 3090, 158 s por toma; con un proveedor en la nube dependerá de latencia y límites de peticiones.

## 4. Legal, ética y plataformas (conviene que lo mire quien corresponda)
- **Clonar anuncios de la competencia 1:1** es el método de fondo. Dónde está el límite de la propiedad intelectual lo decide el área legal, no el método. En el PDF **no mostrar originales ajenos** sin decidir cómo
  (taparlos, usar solo fotogramas generados, o marcar «uso interno»).
- **Claims de salud** (suplementos): cifras de eficacia, promesas médicas y antes/después los validan **los médicos y abogados de DROP**. El PDF no debe sugerir que el flujo evita esa revisión.
- **Personas y voces generadas**: voice changer y clonación de voz con consentimiento; **políticas de Meta** sobre contenido generado por IA (etiquetado) y moderación de cada proveedor.
- **Claves y datos**: nada de claves, rutas con el nombre de usuario ni capturas con datos personales en el PDF.

## 5. Organización y continuidad
- **Es una herramienta personal de Anton**, fuera de git y que no se propone al repo de Lino. Decidir si se comparte, con quién y **quién la mantiene**; el PDF debe decirlo en la portada.
- **Punto único de fallo**: `herramientas/` y `trabajo/` están fuera de git y solo existen en una PC. Conviene una **política de respaldo**: `empaquetar_mesa.py` cada cierto tiempo y copia del zip a un sitio privado
  (Drive del equipo, por ejemplo).
- **Compatibilidad**: solo Windows por ahora; GPU opcional; MCP de Premiere opcional (los demás, CapCut u otro editor).
- **Caducidad**: Omni 1.2 Flash, Nano Banana 2.1, Seedance 2.5 y Qwen3-VL cambiarán. Fechar todo («válido a 28 nov 2026») y tener un **protocolo de revalidación**: repetir T21 f y comprobar que sigue saliendo.

## 6. Cómo se cuenta (comunicación)
- **Público y nivel**: ¿técnico y completo, o ejecutivo y visual? Cambia la longitud y qué se quita (comandos, `logprobs`, `prefill`). Con jerga siempre un glosario.
- **Ejemplos visuales**: elegir fotogramas sin marcas ni claims de terceros; capturas de la mesa sin rutas personales.
- **Propiedad intelectual del método**: los prompts y recetas son **know-how**; poner «uso interno», versión y fecha, y controlar quién recibe el PDF.
- **Quickstart**: una página «tu primera toma en 30 minutos» para quien llegue de nuevo.
- **Un caso narrado de principio a fin** (T21, con las valoraciones) convence más que una lista de reglas; las reglas, en anexo.

## 7. Límites que el PDF debe decir con claridad
- El sistema local **no sustituye el ojo del director**: su confianza no avisa de sus errores (manos y objetos, oclusiones); hay que verificar con imágenes ampliadas y preguntar siempre por la oclusión.
- **La pausa pedida en el prompt no siempre se cumple**; con una acción de objeto en la primera frase sale más larga.
- **Un clip a 360p no permite ver todo**: el atravesado de objetos se escapó en la revisión por fotogramas y lo vio Anton.
- Cada toma sigue necesitando **varias tiradas** (6 en T21); el método las reduce y las hace informativas, no las elimina.
- Hoy es un flujo manual con Claude como operador; no es una aplicación autónoma.

## 8. Cosas que se podrían hacer antes del PDF (opcional, por orden de valor)
1. **Implementar `--api-url`** (proveedor-agnóstico) y probarlo contra un servidor compatible; así lo que dice la documentación sobre otros proveedores deja de ser una promesa.
2. **Validar con 2-3 tomas más** y medir con la rúbrica; da cifras honestas para el PDF.
3. **Hoja de métricas** que se rellene sola: tiradas, coste y tiempo por toma (la mesa ya guarda coste y resultados).
4. **Quickstart de 30 minutos** y una **guía de «qué mirar en un original»** (ya está en `03_METODO_DE_PROMPTS.md`, §9).
5. **Política de respaldo** (el zip periódico a un sitio privado).
6. Decidir el **tratamiento de los originales ajenos** en las figuras.
