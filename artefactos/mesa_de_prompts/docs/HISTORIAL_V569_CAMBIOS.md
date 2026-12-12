# Historial de cambios de la mesa hechos durante V569 (1-2 dic 2026)

> Registro histórico, ya integrado en la mesa (0.1.1 a 0.1.4). Algunas partes cambiaron después: el bloque antiguo «Lo que interpreto de la escena» **ya no existe** (toda tarjeta usa `preguntas`/`respuestas`), `sembrar_toma_video.py --forzar` **ya preserva** `ficha_ia`, `correcciones`, `preguntas`, `respuestas` y `prompt_final`, y Seedance y Minimax H3 a mano son selectores con su guía en `formulas/modelos/`. Se conserva para saber por qué se hizo cada cosa.

Escrito el 1 dic 2026. Ninguno esta commiteado por Claude; el director decide.

## Codigo / ficheros del repo `herramientas/` tocados HOY (sin commit)
1. NUEVO `artefactos/mesa_de_prompts/visor_gemini.py` - segundo visor IA (modelo de Google que ve el video con audio). Dos pasadas por toma (ciega y con contexto), mismo esquema de ficha, salida `CLIPS/mapa/T##.visor_gemini.json`. Modelo por defecto `gemini-3.5-flash` (`--modelo` o `MESA_VISOR_MODELO`).
2. MODIFICADO `artefactos/mesa_de_prompts/index_local.html` - 4 lineas: CSS `.ficha` y, en `renderVideo`, un bloque morado al principio de la tarjeta que pinta el campo `ficha_ia` ("Lo que concluyen los dos visores IA").
3. MODIFICADO `INDICE_HERRAMIENTAS.md` - una linea de indice para `visor_gemini.py` (regla: toda herramienta nueva entra en el indice).

## Ya versionados antes (commit del director): `aprobados_imagenes.py`, `mapa_html.py`, el gancho en `servidor_local.py`, `cambios_mesa.py`.

## Datos nuevos en las tarjetas (no son codigo)
- Campo **`ficha_ia`** (texto) en `V_T##.json`: conclusiones de los dos visores + discrepancias + preguntas. Hoy solo T01-T04.
- OJO: `sembrar_toma_video.py --forzar` BORRA `ficha_ia` y `correcciones` al resembrar. Propuesta: que preserve esos dos campos.

## Datos de proyecto (V569, locales, fuera de git)
- `_mesa_local/criterio_proyecto.md` (historia y lectura de cada escena, para que el visor con contexto y Claude lo usen).
- `CLIPS/mapa/T01..T04.visor_gemini.json`.

## Propuestas que NO he hecho (son ficheros base del mantenedor)
- En `CLAUDE_MESA.md` / `REGLAS_PROMPT_OMNI.md`: incluir el paso "visor IA + ficha aprobada + preguntas por chat antes de escribir el prompt" y la regla "el contexto de la historia se lee antes que los fotogramas".
- Una herramienta que fusione las dos fichas y marque acuerdos/desacuerdos automaticamente (hoy el bloque `ficha_ia` lo redacta Claude a mano).
- Un modo del visor para revisar el clip GENERADO contra el original (misma ficha, comparando momentos clave).

## Rediseño de la tarjeta de video (1 dic 2026, sin commit)
4. MODIFICADO `index_local.html` (`renderVideo`, `editText`):
   - Si la tarjeta trae `preguntas` ([{id,q}]), el bloque "Lo que interpreto de la escena" pasa a "Preguntas de Claude (escribe tus respuestas)": un textarea por pregunta, guardado en `respuestas[id]`. Sin `preguntas` se ve el bloque antiguo (`interpretacion`).
   - Se quita el titulo "Prompt en español: solo se envía cuando lo apruebes" y la caja `prompt_es`. Quedan consideraciones, referencias, ruta, pedido de motor, duracion y frame final.
   - NUEVO boton "Generar prompt" (o "Regenerar"): marca `pedir_prompt` (timestamp). Claude solo escribe el prompt cuando se lo piden (ahorra contexto).
   - "Prompt final que se enviará" ahora es un textarea EDITABLE (`prompt_final`). Aprobar / Pedir cambios / Copiar actuan sobre ese texto. Tarjetas sin `preguntas` (antiguas) parten de su prompt_es+consideraciones+aditivos como valor inicial.
   - `editText` ya no machaca el textarea `#final`.
5. MODIFICADO `generar_tomas.py` (`prompt_final()`): si la tarjeta tiene `prompt_final` no vacio, se envia TAL CUAL (sin consideraciones ni aditivos añadidos); si no, el comportamiento de siempre. La huella usa lo mismo.
6. MODIFICADO `cambios_mesa.py`: vigila `prompt_final`, `respuestas`, `pedir_prompt` y avisa ">>> PIDE QUE GENERES EL PROMPT".
7. Datos: campos nuevos `preguntas`, `respuestas`, `prompt_final`, `pedir_prompt` en `V_T01..V_T04` de V569.
- Aviso: `sembrar_toma_video.py --forzar` tambien borraria estos campos; conviene que los preserve.
8. MODIFICADO `visor_gemini.py`: opcion `--pregunta "..."` (con --forzar si ya hay ficha): pregunta libre al visor Gemini sobre el clip (p. ej. recorrido de camara, puertas, manos); guarda `CLIPS/mapa/T##.pregunta.json` con respuesta y tokens, sin las dos pasadas. Coste ≈ $0,02 por pregunta (T04: 1.514 entrada, 722 salida, 1.456 pensamiento).
Leccion V569 (T04): la coreografia de camara se pregunta a Gemini ANTES de escribir el prompt; mi spec decia "pomo a la derecha, mano derecha" y era al reves.

## Seedance A MANO (2 dic 2026, sin commit)
9. MODIFICADO `index_local.html`:
   - Boton "Seedance a mano (no API)" junto a los de "Pedir a Claude": marca `motor_manual: "seedance"` en la tarjeta (y quita el pedido por API).
   - Nueva etapa/estado "Clip para Seedance (a mano)" (tambien "Clip de Seedance por revisar" / "Clip para Seedance: pide cambios"); solo cuentan los clips con `via` `seedance` o `manual`, los intentos de Omni no.
   - Panel con el prompt de Seedance editable (`prompt_seedance`, boton Copiar), duracion sugerida (`duracion_seedance`) y las imagenes en orden @Image1.. (`refs_seedance`, con su ruta).
   - El panel de subida de Flow, con `motor_manual`, se titula "Subir el clip que generé a mano en Seedance" y guarda el clip como `via: "manual"`, estado POR REVISAR (no aprobado). Los creditos de `manual` suman en la cabecera como los de Flow.
10. MODIFICADO `generar_tomas.py`: salta las tarjetas con `motor_manual == "seedance"`.
11. MODIFICADO `cambios_mesa.py`: vigila `motor_manual` y `prompt_seedance`.
Datos V569: `motor_manual`, `prompt_seedance`, `duracion_seedance`, `refs_seedance` en V_T01, V_T04, V_T05, V_T29, V_T37 (prompts hechos con la lectura de Claude + Gemini; T05/T29/T37 con visor_gemini).

12. **Tarjetas Seedance a mano (index_local.html)**: con `motor_manual:'seedance'` ya no se muestra el bloque de Omni (caja «Prompt final» y botón «Generar prompt»). El botón pasa a «Regenerar prompt de Seedance» (marca `pedir_prompt`; Claude lo escribe en `prompt_seedance`) y «Copiar prompt» copia el de Seedance.
13. **Datos V569 (no es del repo de la mesa)**: T01, T04, T05, T29, T37 con `ficha_ia` y `preguntas`/`respuestas` al día; T07, T16, T18, T19, T24, T25 con `correcciones`, `ficha_ia` y `prompt_final` rehechos con la nota del director (estado pendiente de su OK).
   Lección general para `REGLAS_PROMPT_OMNI.md`: si una toma de diálogo pierde frases, quitar tramos mudos y hacer que hable mientras se mueve; si la voz de una frase la dice el personaje equivocado, fijar en «Voces» quién habla primero y que el otro no habla hasta su segundo; si un objeto de escena desaparece, declararlo visible en todos los fotogramas y no taparlo ni acercar tanto el zoom que salga de cuadro.
