---
name: estandar-prompt-flow-omni
description: Formato de prompt que Flow (Omni 1.2 Flash) acepta en V462; el estructurado largo y las palabras de violencia/desprecio fueron rechazados por politicas
metadata:
  node_type: memory
  type: feedback
  originSessionId: 383e0b35-ca49-4e51-9dc7-ab219205e0fb
  modified: 2026-11-13T17:09:59.097Z
---

Estandar validado por Lino el 13 nov 2026 (escalon 2 de la prueba): UN parrafo corriente en ingles, "Single continuous shot, locked-off camera...", acciones fisicas simples ("pulls the chair a little toward herself with a loud wooden scrape", "lowers the handbag... soft thud"), emocion con gestos pequeños (eyebrows lift, lips part, hand slips) y "serious and quiet", cierre "Candlelight, warm golden tones. No dialogue." Sin nombres en la accion, sin bloques de reglas negativas.

**Why:** Flow rechazo por politicas cuatro versiones de P001 (la estructurada larga con References/Characters/Props, la suavizada, la del susto y el original v1 con nombres, "bloated belly", "elderly Mexican"). La imagen no era el problema (Lino la genero). Palabras sospechosas: shove, throw, force, violent, contempt, disdain, humiliation, hurt, cold, stern, frightened, elderly.

**How to apply:** al escribir cualquier prompt de Flow de V462 usa este formato corto; las frases en español van como `says, in Mexican Spanish, in a low, slow, firm voice: "..."` con la hora limite de fin. Si un plano se rechaza, bisecar por escalones (solo accion -> emocion -> tiempos). Pendiente: reescribir los demas txt (P006 en adelante) con este formato. Relacionado: [[ia-drama-v462-escenarios-y-magnific]].

**Actualización 13 nov (noche):** Lino exige que la DURACIÓN vaya DENTRO del prompt (primera línea "Duration: N seconds.", y los segmentos suman N) y que cada prompt siga la estructura de la empresa (drama-ad-machine/prompt-grammar: Single continuous shot / References / Characters / Place and anchors / Props / Event script por segundos con "At the end," / Emotion / Voices / Sound / Consistency), conservando los cuidados de vocabulario. Se quitó "Mexican" (candidato al bloqueo de P002, "sensitive words"); idioma de voz = "in Spanish". Rehecha FLOW_P001-P005B.txt (v4); el resto de txt sigue en v3 corto y hay que rehacerlos si funciona.

**Estado 13 nov (noche, 2):** los 18 txt de FLOW/ (P001-P164, 170 planos) ya estan en v4 (estructura de la empresa + Duration dentro del prompt), verificados por script; respaldo v3 en FLOW/v3/ y especificacion en FLOW/_ESPEC_v4.md. Pendiente: que Lino los pruebe en Flow (si 'in Spanish' pasa pero se quiere acento mexicano, probar 'Mexican Spanish').

**Estrategia validada en Flow (14 nov 2026, P096):** lo que bloqueaba era la frase citada suelta ("Hay que tomarlas por dentro"), no la estructura. Sin comillas pasa pero Rosa improvisa. Funciona: estructura de empresa + UNA linea de contexto antes de la frase citada ("she explains to someone beside her how to take bitter herbs in a soft capsule, and says calmly, in Spanish: \"...\""), sin gestos atados a palabras, sin "frase sin terminar", sin delantal ni "joven fuera de cuadro", voz = "She is the only speaker.", consistencia corta ("eyes slightly to the right of the camera, never into the lens"). Aplicado a P093-P102 (original en FLOW/v4_pre_estrategia/); Lino dira cuando aplicarlo al resto. Script: trabajo/videos/V462/fix_flow_P093_P102_estrategia.py. Lino genera P096+ a mano en Flow (la API de Omni llego a 40 peticiones/dia).

**14 nov 2026 (noche):** la estrategia se aplico tambien a los 70 planos sin clip (P013, P019, P021, P031, P044, P076 y P103-P161); los que ya tenian clip o estaban validados (P011, P012, P001-P092 con clip, P093-P102 ya hecho antes) no se tocaron. Copia previa en FLOW/v4_pre_estrategia/; verificador trabajo/videos/V462/verif_estrategia.py (0 fallos).

**P106 (14 nov 2026):** Lino aprobo el par de fotogramas P106a (inicial: bolsa cerrada, tira arrancada en la cama) y P106b (final: bolsa abierta, misma tira, color igualado al inicial), en IMAGENES/final/. Se usan como primer y ultimo fotograma de Frames to Video; el P106.png viejo sigue ahi sin usar. Aprendido: no elegir ni dar por buena una imagen sin su OK; enseñar las opciones.
