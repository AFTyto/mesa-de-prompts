# 07 · Caso real: T21, de un 6 a un 10

T21 es una toma de gimnasio de V565: el coach (a la izquierda del plano) deja una mancuerna en el rack y camina con ella (a la derecha) mientras dice una frase larga. Es una toma **compleja**:
dos personas, un objeto que cambia de mano y se deja, caminata con seguimiento de cámara y una frase de 20 palabras. Esta es la historia de cómo se llegó a un 10/10, con las valoraciones de Anton.
Los ficheros de cada paso están en `ejemplos/`.

## Punto de partida

El prompt aprobado antes del flujo nuevo, valorado como **6/10**, había necesitado varias rondas de corrección (la pesa desaparecía en el aire, una pausa donde no debía, la frase sin terminar…).
Ese prompt está en `ejemplos/T21_prompt_anterior_6de10.txt`.

## Paso 1 · El sistema local (158 s)

- **Mapa de acciones** (`ejemplos/T21_mapa_acciones.jpg`): Claude lo mira y escribe el checklist (`ejemplos/T21.checklist.json`): 5 preguntas con 3 formulaciones, una zona de «mano y rack» y los dos personajes.
- **`checklist_toma.py`** devuelve la línea de tiempo (`ejemplos/T21.timeline.txt`):
  - la pesa deja de estar en la mano hacia **1,1 s** (entre 0,75 y 1,5 s), certeza alta y el 8B de acuerdo;
  - la mano queda quieta de 0,75 a 2,5 s; gesto de mano abierta de 2,75 a 3,5 s;
  - cámara fija hasta 2,5 s y en movimiento después;
  - ella deja de mirarlo a los 4,0 s; habla solo él (dos transcripciones coinciden: de 0 a 5,7 s);
  - lo incierto (mano sobre el rack, «toca a la mujer», mirada hacia abajo) quedó marcado, y generó una tira densa (`ejemplos/T21_tira_densa_original.jpg`).
- **Fallos del sistema**: `anda_mujer` dijo «nunca» con confianza (caminan los dos); la boca abierta no cubre toda la frase. Y marcó «la mano toca el cuerpo de la mujer» sin que nadie entendiera entonces que era una **oclusión**.

## Paso 2 · T21 b: 7/10

Prompt escrito solo desde esa línea de tiempo y las reglas de Omni. Arrancaba del estado posterior a soltar la pesa (receta 5b). Resultado: la frase sale completa, el gesto y el andar
empiezan justo en «hay que arreglar» (3,08 s), caminan hacia la izquierda del plano, Roxana desvía la mirada. Faltó: cola muerta de 3,7 s (a Anton no le importa) y una pausa de 1,04 s.
Correcciones de Anton: izquierda/derecha son las del plano; Roxana mira al frente, a la pesa, a las acciones (la mirada fija en la persona no es natural); se conserva la pausa; 10 s.

## Paso 3 · Quiere dominar la pesa: T21 c, d y e

Anton: dominar la interacción con objetos sube el realismo de toda la producción. Se pasa a **hacer la acción** con el frame anterior y micropasos de contacto.
- **c** (frame anterior): la pesa se lleva y se deja muy bien, pero **encima de otras mancuernas** (las atraviesa); acting general peor que b.
- **d** (c + estado posterior como sexta referencia): **bastante mala** en general. La sexta referencia empeora todo.
- Al comparar los prompts párrafo a párrafo apareció una **regresión mía**: en c y d había cambiado «ritmo medio-lento» por «medio» y reescrito seis párrafos. Lección: una variable cada vez.
- **Dato de Anton**: el hueco libre está más a la derecha del plano que la última mancuerna.
- **e** (b + tramo de la pesa con el lugar corregido): ubica bien la pesa, **7+**, pero la intenta dejar **de pie** y luego «desaparece».
- **b2** (repetición exacta de b) = **8+**: b es estable; pausa de 0,96 s frente a 1,04 s.

## Paso 4 · Las dos claves de Anton y T21 f: 10/10

Mirando el original y el clip, Anton ve dos cosas que el sistema no daba:
1. Las mancuernas del rack están **acostadas**; Omni la deja de pie y por eso «desaparece».
2. El original deja la pesa **detrás de la actriz**, que tapa el instante del apoyo: es un recurso de **oclusión**. «Podemos usar esos recursos: tapar esos errores con la actriz o con otras cosas para evitar que se vea desaparecer una mancuerna en el aire, dando la sensación de que sí la deja.»

T21 f (`ejemplos/T21f_prompt.txt`) = e + mancuerna acostada y apoyo tapado por Roxana. Resultado: **«ES UN DIEZ»**. (`ejemplos/T21f_zoom_oclusion_clip_generado.png` y `T21f_mapa_clip_generado.jpg`.)
El falso positivo del sistema («la mano toca a la mujer») era esa misma oclusión.

## Lo medido en el audio (silencio de fin de «pesa,» a inicio de «hay»)

- Original: ≈ 0,35 s. T21 b: 1,04 s · b2: 0,96 s (sin acción de objeto). c: 1,44 s · d: 1,38 s · e: 1,64 s (con acción en la primera frase) · f: 1,02 s.
- La pausa pedida (0,5 s, 0,3 s, o con tiempos) **no se cumple**; con una acción de objeto en la primera frase tiende a salir más larga y con micropausas. Para Anton las pausas de b eran correctas.
- Un error mío de medida: cité 0,7 s para la pausa del original; era la medida de inicio a inicio. Desde entonces las pausas se miden de fin a inicio.

## Coste

Seis tiradas de Omni a 360p y 10 s (b, b2, c, d, e, f): unos $0,23 cada una, ≈ **$1,38** en total, más 158 s de la PC local para el análisis.

## Lo que se aprendió

1. El sistema local da *cuándo* y *cuánto*; el ojo de Anton da *cómo lo resuelve el original*. Las dos cosas juntas dieron el 10.
2. **Copiar el recurso del original** (oclusión) es mejor que pedirle a Omni que muestre un contacto delicado.
3. Decir **dónde** (lado del plano) y **cómo** (orientación) deja el objeto; no basta con «déjala en el rack».
4. **Una variable cada vez** y comprobarlo con un diff.
5. Un falso positivo repetido del modelo puede ser una pista (oclusión): preguntarlo siempre.
6. Un solo caso no demuestra que el flujo funcione en cualquier toma: hay que validarlo con otras tomas que necesitaron varias correcciones (T35, T42, T44…).
