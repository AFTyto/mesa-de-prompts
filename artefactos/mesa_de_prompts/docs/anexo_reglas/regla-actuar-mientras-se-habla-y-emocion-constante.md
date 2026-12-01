---
name: regla-actuar-mientras-se-habla-y-emocion-constante
description: "IA Drama/Omni (V623): se actua MIENTRAS se dice el dialogo (nunca accion y luego dialogo), el personaje tiene una sola emocion constante sin escalada, y las tomas partidas llevan el dialogo completo con el mismo acting"
metadata:
  node_type: memory
  type: feedback
  originSessionId: a4f157f4-b854-469b-92ca-f2fda6613737
  modified: 2026-11-25T19:04:21.608Z
---

Reglas de Anton del 25 nov 2026 (V623, Omni), en mayusculas y como "REGLA, NUNCA JAMAS":

1. **Actuar mientras se habla.** Nunca "primero la accion y luego el dialogo": el dialogo empieza en el segundo 0 y toda la accion ocurre mientras se dice; la toma acaba al terminar la ultima frase (<= 1 s de aire). **Why:** lo que no tiene dialogo se corta en montaje, asi que esos segundos se pagan y se tiran. **How to apply:** en "Guion de eventos" escribir "Mientras grita la frase X, hace Y"; nada de "al inicio calla/actua y luego habla", ni cola larga tras la ultima palabra.
2. **Emocion unica y constante.** Si el personaje es furioso (Él de V623: furia, enojo y desesperacion), lo es del primer al ultimo fotograma: nada de "va de menos a mas", "cada vez mas frenetico", "incredulidad", "mas bajo". Mismo nivel de rabia y de volumen en todas las frases y tomas. **How to apply:** bloques Emocion y Voces sin escalada; voz rasposa, desgarrada y furiosa (la de T12 v1 se tomo de referencia).
3. **Tomas partidas del mismo dialogo (V623 T11, T12, T13):** cada una lleva el dialogo COMPLETO de las tres, con el mismo acting furioso y violento (sacudir el paquete con fuerza, cara muy roja); Anton las superpone en montaje. Duracion 7 s.

4. **Cara roja desde el primer fotograma (MUY IMPORTANTE, 25 nov, V623):** Omni la pierde si solo se dice "enrojecida"; hay que decir "rojo encendido, rojo tomate, como quemados, cara y cuello, ya rojos al empezar" en Personajes, Emoción y resumen, y avisar de que el retrato de referencia tiene piel normal (usarlo solo para rasgos y pelo).
5. **Voz de referencia:** la de T12 v2 (aguda, rasposa, desgarrada, "ya no puede más", grita desde la primera palabra, a toda velocidad); usarla en todas las tomas de Él. **Sin música** (decirlo explícito en Sonido).
6. **Golpes con objeto (portátil en los hooks):** violencia enorme, "como si fuera indestructible", hace temblar la mesa y rompe la paz de la oficina, sin romperse. Paquete: sacudirlo con fuerza. Si sale de cuadro, que no reaparezca ni aparezca un segundo paquete.

Ver [[regla-acting-prompt-omni-v565]] y [[regla-acting-y-voces-omni]]. Los prompts reescritos se dejan en estado pendiente para que Anton apruebe y diga "lanza".
