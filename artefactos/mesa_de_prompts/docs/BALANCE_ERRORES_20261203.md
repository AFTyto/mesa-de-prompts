# Balance de errores del director (V565, V569, V623) · 3 dic 2026

Base: 130 notas del director (pedidos de cambio, notas de clips rechazados y correcciones) en 3 proyectos, clasificadas por palabras clave (`python lecciones.py --balance`; una nota puede caer en varias familias; 8 quedaron sin familia). Es una lectura orientativa, no una medición exacta: el reparto cambia si se afinan las palabras clave. Se repite con el mismo comando cuando haya más proyectos.

## Qué falla más (tomas distintas con esa nota)

| Familia | Tomas | ¿Se corrige desde el prompt? |
|---|---|---|
| audio (sobrante, frases que faltan, voz que cambia, frase de otro hablante) | 18 | Sí: cierre de audio explícito, clip más largo, que hable mientras se mueve (L07) |
| atrezzo (objeto de más/menos/equivocado) | 17 | En parte: lista cerrada de objetos en cuadro (L02); si el frame ya lo trae mal, no |
| acción y diálogo (por separado, ritmo, pausas) | 15 | Sí (L05) |
| identidad / cuerpo / aspecto | 12 | No: es de la hoja de personaje y las imágenes (L11) |
| interacción con objetos | 10 | En parte: receta T21 y frame posterior (L10); límite de Omni → Seedance a mano |
| paquete mal integrado | 10 | No del todo: es trabajo de imagen; sí «estándar de oro» y copiar a la vecina aprobada (L03, L16) |
| fondo / escenario / luz | 10 | No: es del frame y del swap; sí citar la toma con el fondo aprobado (L01) |
| emoción no constante | 9 | Sí (L04) |
| pose o estado del segundo 0 | 9 | Sí (L06) |
| mirada / lados del plano | 7 | Sí (L08) |
| cámara (zoom, corte, plano secuencia) | 7 | En parte: línea concreta de cámara (L09); si falla dos veces, Seedance a mano o frame nuevo |
| swap que no copia la referencia | 7 | No: es de imagen (L12) |
| continuidad con la toma vecina | 5 | Sí: copiar a la aprobada (L16) |
| intención mal leída | 4 | Sí: es lo que ataca la intención por actor y de escena (L14) |
| el fallo viene del frame base | 3 | No con prompt: hay que rehacer el frame (L15) |
| repetir lo que ya salió perfecto | 1 | Sí (L17) |

## Lo que se ve

1. **Las reglas ya existían y los errores se repiten.** Emoción constante, acción mientras habla, mirada del plano y objetos ya eran reglas de Anton; en V623 siguen apareciendo en mayúsculas («SIEMPRE ROJO», «MIENTRAS DIALOGA ACCIÓN»). El problema no es saber la regla sino aplicarla en cada toma. Por eso las lecciones ya no viven solo en documentos: `contexto_toma.py` las pone delante de Claude al escribir cada prompt.
2. **Casi la mitad es de imagen, no de prompt:** identidad, paquete, fondo, swap y frame base. Ningún texto de prompt lo arregla; ahí ayudan las lecciones de proceso (fondo aprobado por pose de cámara, «estándar de oro», rehacer el frame tras dos intentos).
3. **El audio es lo más repetido en vídeo** y es lo más barato de corregir con prompt: cierre explícito, clip más largo si faltan frases, sobrante solo al final.
4. **Los clips «casi bien» se pierden por un detalle** (una pausa, un sobrante, un objeto de más): una lista de comprobación final por toma ahorra intentos.

## El circuito de mejora continua

1. El director deja una nota (en el pedido de cambio o en el clip).
2. `cambios_mesa.py` la etiqueta con su familia y dice si **ya había lección** («no se aplicó: reescríbela más fuerte») o **no** («propón una»).
3. Claude añade o refuerza la lección con `lecciones.py --anadir FAMILIA --regla "..."` (queda «por validar»); cuando Anton confirma con un clip aprobado, `--validar FAMILIA`.
4. Al escribir cada prompt, `contexto_toma.py T##` junta intención de escena y actores, arco, vecinas, lecciones aplicables y fallos previos.
5. `lecciones.py --balance --guardar` mide: cuántas tomas por familia y **cuántas notas siguen llegando después de la fecha de su lección**. Si una familia sigue creciendo con lección, la lección no sirve y se reescribe o se pasa a otro mecanismo (frame, motor).
