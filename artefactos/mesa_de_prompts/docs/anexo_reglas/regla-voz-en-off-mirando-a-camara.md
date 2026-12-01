---
name: regla-voz-en-off-mirando-a-camara
description: "Drama IA de Anton (V565 en adelante): las voces en off NO se generan en off; se generan con el hablante mirando a camara y en edicion solo se usa el audio (unica forma de mantener la voz)"
metadata:
  node_type: memory
  type: feedback
  validado: "21 nov 2026, orden directa de Anton (aun sin probar)"
  originSessionId: 1bccc344-e18f-4d67-acc4-f5c60fc2cf23
  modified: 2026-11-21T20:46:56.683Z
---

Las frases de **voz en off** de un drama (p. ej. el coach sobre las animaciones del V565) **no se generan como "off"**: se genera la toma con el **hablante en pantalla mirando a cámara** diciendo la frase, y Anton en edición **usa solo el audio** y pone encima la animación o el plano que toque.

**Why:** es la única forma de mantener la consistencia de voz (Omni da la misma voz si el personaje habla en pantalla; una toma "sin cara" cambia de timbre). Excepción a [[regla-nunca-mirar-a-camara]]: estas tomas SÍ miran a cámara.

**How to apply:** en el mapa de tomas, toda frase marcada "voz en off" es una toma normal del hablante, de frente a cámara, con su escenario y su hoja de personaje; no se generan animaciones salvo que Anton las pida aparte. Las animaciones de intestino/biofilm/cápsula las pone él en edición. Ver [[v565-no-me-esperes-despierto]] y [[flujo-mesa-de-prompts-anton]].
