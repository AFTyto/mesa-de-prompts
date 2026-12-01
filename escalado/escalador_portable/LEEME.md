# Escalador portable 360p/720p -> 1080p (sin ComfyUI)

Este documento está escrito para que **cualquier Claude (o persona) que no sabe nada del proyecto** pueda escalar un vídeo por sí solo.

## Qué es y para qué sirve

Lleva un vídeo vertical de baja resolución (360p, 720p...) a **1080x1920** con el mismo método que usamos en ComfyUI ("upscale basic"):
la receta exacta del workflow `upscale basic.json`:

1. **Rama A:** el vídeo original escalado directamente con **lanczos** a 1080 de ancho.
2. **Rama B:** el vídeo pasado por **2xNomosUni_span_multijpg_ldl** (duplica la imagen) y después **lanczos** hasta 1080.
3. **Mezcla** de las dos ramas (ImageBlend "normal", factor 0,65): **65 % Nomos + 35 % lanczos**.
4. **Grano fino** del nodo Film Grain del flujo (cantidad 0,015, tamaño 0,1, sin color, sombras 0,2, modo Smooth). Es ruido de unos 0,2 niveles sobre 255: casi invisible, pero está en el flujo y se replica.

Mantiene el audio y los fps. Con `--sin-mezcla` hace solo Nomos y con `--sin-grano` omite el grano (no son la receta estándar).
Si el vídeo **ya tiene 1080 o más de ancho, lo copia sin tocar** (los paquetes de producto y lo hecho en Flow no se reescalan).

Funciona **sin ComfyUI y sin CUDA**: usa ONNX Runtime con DirectML (Windows: AMD, NVIDIA e Intel) y cae a CPU si no hay GPU compatible.

## Cómo escalar un vídeo (la forma corta)

Requisito único: **Python 3.9 o superior** y internet la primera vez (se instalan las librerías solas en una carpeta `.venv` de aquí; no se toca el Python del sistema).

```
python escalar.py ruta\al\video.mp4
```

Deja `ruta\al\video_1080.mp4` al lado del original. Para elegir la salida: `python escalar.py video.mp4 -o carpeta` (mismo nombre dentro de la carpeta) o `-o salida.mp4`.

La **última línea** que imprime es el resultado:

- `OK <salida> | entrada 360x640 (360p) -> salida 1080x1920 | N fotogramas en T s (X fps) | motor DmlExecutionProvider`
- `OK <salida> | entrada ... ya >= 1080 de ancho: COPIADO sin reescalar` (no hacía falta escalar)
- `ERROR <tipo> <mensaje>` (algo falló; el mensaje dice qué)

## Antes de usarlo en una PC nueva: comprobar que funciona

```
python escalar.py --info       # dice qué acelerador ve (DmlExecutionProvider = GPU) y qué ffmpeg usa
python escalar.py --probar     # crea un vídeo de 3 s en 360p, lo escala y dice PRUEBA CORRECTA o CON PROBLEMAS, con la velocidad
```

Referencia (RTX 3090, DirectML): 360p -> 1080p con la receta completa a ~3,7 fps (un clip de 8 s tarda ~1 min; el modelo corre en GPU, la mezcla y el redimensionado en CPU); solo Nomos, ~7 fps. 720p es más lento. En CPU será bastante más lento pero funciona.
**Probado en dos PC con AMD (una con 16 GB de RAM): funciona. Si lo pruebas en otra, apunta**: la línea `motor ...` (debe decir `DmlExecutionProvider`), los fps, y si aparece algún `ERROR`.

## Con una página web (subir un vídeo y verlo en 1080)

Windows: doble clic en `ABRIR_ESCALADOR.bat`. En cualquier sistema: `python servidor_escalador.py` y abrir http://127.0.0.1:8770.
Se arrastra un vídeo, se elige el motor (automático por defecto) y se pulsa **Escalar a 1080**. Muestra el original y el resultado juntos, la resolución de cada uno y un botón de descarga.
Si el vídeo subido está en 720p lo detecta y lo lleva también a 1080; si ya es 1080, lo copia.
Los ficheros quedan en `_web/entrada` y `_web/salida`.

## Opciones de escalar.py

| Opción | Qué hace |
|---|---|
| `--ancho 1080` | ancho final (por defecto 1080; el alto sale de la proporción, 1920 en vertical 9:16) |
| `--motor auto\|dml\|cuda\|cpu` | forzar acelerador. `auto` elige CUDA, si no DirectML, si no CPU |
| `--tile 512` | tamaño de tesela. Fotogramas grandes (720p) se procesan por teselas de tamaño fijo, más estable y con menos VRAM. `0` = fotograma entero |
| `--sin-mezcla` / `--sin-grano` | solo Nomos / sin grano (por defecto: receta completa 65/35 + grano) |
| `--crf 14` | calidad del mp4 de salida (menos = mejor y más pesado) |
| `--estado f.json` | escribe el progreso en un json (lo usa la página web) |

## Si algo falla

- **`ERROR ... falta el modelo`**: no está `modelos/2xNomosUni_span_multijpg_ldl.onnx`. Se regenera desde el `.safetensors` original con `python convertir_modelo.py <ruta .safetensors>` (necesita `pip install torch spandrel onnx`; solo hace falta una vez, en cualquier PC).
- **Dice `CPUExecutionProvider` en una PC con GPU**: DirectML no ve la tarjeta. Actualiza el driver de la GPU; en Linux, DirectML no existe (ver abajo).
- **Error de memoria en GPU con 720p**: bajar la tesela, `--tile 256`.
- **El `.venv` se estropeó**: borrar la carpeta `.venv` y volver a lanzar.
- **Linux o Mac**: se instala `onnxruntime` normal (CPU). Para AMD en Linux habría que sustituirlo por un onnxruntime con ROCm/MIGraphX; no está probado.

## Qué contiene esta carpeta

- `escalar.py`: el escalador (un solo fichero; prepara su entorno).
- `modelos/2xNomosUni_span_multijpg_ldl.onnx`: el modelo (1,6 MB), convertido del `.safetensors` del flujo de ComfyUI. Diferencia máxima con el original: 3e-5 (inapreciable).
- `convertir_modelo.py`: regenera el `.onnx` desde el `.safetensors`.
- `servidor_escalador.py`, `index.html`, `ABRIR_ESCALADOR.bat`: la página de prueba.
- `.venv/`, `_prueba/`, `_web/`: se crean solos al usar; no hay que llevarlos a otra PC.

## Verificación de calidad hecha (en la PC de origen)

- **La receta se copió del workflow real** (`upscale basic.json`): lanczos x3 -> imagen 1 y Nomos -> lanczos x1,5 -> imagen 2 del ImageBlend (0,65, normal), y después Film Grain. ComfyUI estaba cerrado, así que no se pudo ejecutar el flujo original para comparar; en su lugar se comprobó contra la fórmula (0,35·A + 0,65·B): **43 dB de PSNR** en un fotograma de V565 T08 v2, que es solo la recompresión del mp4. El modelo ONNX da lo mismo que el `.safetensors` (diferencia máxima 3e-5).
- Diferencias conocidas con el flujo de ComfyUI: Nomos corre en float32 (el flujo usa bfloat16, que es menos preciso), el patrón del grano no es idéntico píxel a píxel (misma intensidad estadística), y la salida se codifica con crf 14 (el visor del flujo usa crf 19 medium).
- **Pendiente:** cuando ComfyUI esté abierto, escalar un mismo clip con el flujo original y con este script y comparar plano a plano.

## Cómo se conecta con la mesa de prompts

Al aprobar un clip de 360p, `aprobados.py` lo escala solo: usa ComfyUI si está abierto y, si no, **este escalador**. Se puede forzar con la variable de entorno `MESA_ESCALADOR=comfy` o `MESA_ESCALADOR=portable`. El resultado va a `TAKES_1080/` y `APROBADOS_1080/`.
