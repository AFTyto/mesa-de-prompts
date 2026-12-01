---
name: regla-copiar-movimientos-con-frames-de-pose
description: "IA Drama/Omni - para copiar un movimiento del original hay que entender el acting y usar frames de pose inicial y final; si no se resuelve, pedir ayuda a Anton"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 071bfcbf-813f-4e1d-9977-936cf2ff989f
  modified: 2026-11-19T14:12:11.622Z
---

Para copiar un movimiento original en Omni (V561 P009: Rafa gira la cabeza de Monica a Mari), no basta con describirlo con palabras: hay que entender bien el acting y lo que sucede, y usar **frames de pose** (inicial y final) para fijar la accion.

**Why:** el P009 fallo 3 veces solo con texto (se quedaba de perfil, miraba mal). Salio "espectacular" cuando Anton dejo la pose inicial y la final y se las pase a Omni como refs (primera = primer fotograma, segunda = pose de llegada) con el movimiento descrito en tramos: mirada A, giro largo cruzando el cuadro, pose B, frase.

**How to apply:**
- Antes de generar, mirar el original fotograma a fotograma (tira) y escribir la accion por tramos de tiempo.
- Pasar a Omni el frame inicial y un frame de la pose final (en `refs`, `rehacer_lote.py` acepta `refs`), diciendo "the second image is the exact pose he ends in".
- Si no logro resolverlo tras entender el movimiento, NO insistir a ciegas: pedir asistencia a Anton para que lo explique con palabras o genere a mano un frame completo (pose).
- Relacionado: [[regla-acting-y-voces-omni]], [[estandar-prompt-flow-omni]].
