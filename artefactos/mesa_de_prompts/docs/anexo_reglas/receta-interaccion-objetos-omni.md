---
name: receta-interaccion-objetos-omni
description: "Receta 2 validada (T21 c/d, 28 nov) para que Omni HAGA acciones con objetos (frame anterior + micropasos de contacto + única mancuerna que se mueve); y hallazgo de que la pausa pedida NO se cumple"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 1bccc344-e18f-4d67-acc4-f5c60fc2cf23
  modified: 2026-11-28T17:28:25.507Z
---

Anton (28 nov 2026): dominar la interacción con objetos es muy importante para subir el realismo; no se esquiva con el frame posterior (receta 5b) salvo que falle.

**Valoración de Anton (28 nov, viéndolo): el MOVIMIENTO de dejar la pesa sale «extremadamente bien» (c la mejor), pero falla el LUGAR: la deja encima de otras mancuernas, atravesándolas; el hueco libre estaba justo al costado, hay que decir dónde (lado del plano). El acting general fue mejor en b (sin acción de objeto), c bien, d bastante mala (la 6.ª referencia no usar). Mi zoom a 360p no detectó el atravesado.**

**Receta del MOVIMIENTO (T21 c y d, dejar una mancuerna en el rack):** frame inicial = estado ANTERIOR (objeto en la mano); micropasos de contacto en orden con la mirada (baja la mirada, baja el objeto al hueco, lo apoya con golpe sordo, abre los dedos, retira la mano vacía, levanta la mirada); bloque Objetos «una sola mancuerna se mueve, las demás nunca, queda en el hueco siempre visible, no desaparece/flota/se duplica»; «la acción dura menos de dos segundos»; sonido del contacto. Detalle en `REGLAS_PROMPT_OMNI.md` §5c.

**Dato del hueco (Anton):** el hueco libre del rack de T21 está más a la DERECHA DEL PLANO que la última mancuerna de la fila; el prompt debe decir el lado del plano, que no toca otras al llevarla y que nunca la apoya encima ni atraviesa. **Regresión mía:** en c/d cambié «ritmo medio-lento» por «medio» y reescribí 6 párrafos; al probar una variante cambiar solo lo que se prueba y comprobar con diff contra el prompt que funcionó. T21 e (= b + tramo de la pesa con el lugar corregido) y T21 b2 (repetición exacta de b) quedan pendientes de su OK.

**Valoración y recursos (Anton, 28 nov):** b2 = 8+ en acting; e = 7+ (ubica bien la pesa pero la deja PARADA y luego «desaparece»). Recursos: (1) decir que las mancuernas del rack están ACOSTADAS (horizontales, mango paralelo a la repisa) y la suya queda igual; (2) OCLUSIÓN: el original deja la pesa DETRÁS de la actriz, que tapa el apoyo; copiar ese recurso (tapar el error con la actriz u otros elementos) para que no se vea desaparecer una mancuerna en el aire pero dé la sensación de que la deja. T21 f lo probó y **Anton lo valoró 10/10 (28 nov)**: la receta completa funciona (frame ANTERIOR + micropasos de contacto + lugar en el plano + acostada + oclusión tras la actriz, sobre el texto de b). Método: ante un contacto delicado, mirar cómo lo resuelve el ORIGINAL y copiar ese recurso en vez de pedirle a Omni que lo muestre. Lección para el sistema: los falsos positivos repetidos de «la mano toca el cuerpo de la mujer» eran probablemente esa oclusión; el checklist debe preguntar si la mano u objeto queda tapado por otro personaje.

**Hallazgo negativo:** la pausa pedida NO se cumple (0,5 s -> 1,04 s; 0,3 s -> 1,44 s; con tiempos -> 1,38 s; el original tiene ≈0,35 s). Cuanto más se menciona, más larga. Las pausas se miden de FIN de palabra a INICIO de la siguiente (yo cité 0,7 s por error al medir inicio a inicio). MEDIDO (28 nov): con la acción de la pesa en la primera frase la pausa de la coma sale 1,4-1,6 s (c 1,44, d 1,38, e 1,64) frente a ≈1,0 s sin acción (b 1,04, b2 0,96, reproducible); la acción estira la primera parte y mete micropausas. Opción pendiente: separar la acción en una toma corta propia y montarla con una toma tipo b. Ver [[regla-mirada-natural-secundarios]], [[regla-izquierda-derecha-del-plano]] y [[herramienta-mapa-acciones-tomas]].
