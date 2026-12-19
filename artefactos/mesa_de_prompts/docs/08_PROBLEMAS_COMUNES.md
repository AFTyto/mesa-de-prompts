# 08 · Problemas comunes y cómo se resuelven

## La mesa
- **No abre o no se ve lo nuevo**: el servidor viejo sigue vivo con código antiguo. `CERRAR_MESA.ps1` y luego `INICIAR_MESA_FONDO.ps1` (o `REINICIAR_MESA.ps1`). Comprueba http://127.0.0.1:8765/api/state.
- **«Puerto 8765 en uso»**: la mesa ya está arrancada; ábrela en el navegador.
- **Una tarjeta aparece aprobada antes de lo previsto**: Anton puede aprobarla desde la página. Antes de editar un prompt por script, **leer el estado de la tarjeta** y comprobar que cada sustitución encontró su texto (los scripts de ajuste usan `assert`).
- **Una tarjeta de prueba pisa la oficial**: usa ids que no casen con `V_T\d+` (por ejemplo `V_T21B`) para que `aprobados.py` no la copie a `APROBADOS_1080/`.
- **Un clip aprobado no se escala**: mira el interruptor **«Escalado auto» de la barra** — si está APAGADO (así se trabaja con Claude, que ocupa la VRAM) al aprobar no se escala nada: pulsa **«Escalar todos»** cuando la GPU esté libre. Si el interruptor está encendido y aun así no escala: ComfyUI cerrado → `aprobados.py --todo` desde el proyecto.
- **Un clip de 360p aprobado no se escala**: ComfyUI cerrado. Ábrelo y lanza `aprobados.py --todo` desde el proyecto.

## Generación
- **Omni bloquea por moderación**: no se cobra; reintentar. Si el disparador es la imagen (torso descubierto), cambiar el frame o usar Seedance/Flow (ver `03_METODO_DE_PROMPTS.md` §5).
- **La pesa (u otro objeto) desaparece, se duplica o se atraviesa**: receta completa de objetos (frame anterior, micropasos, lugar en el plano, orientación, oclusión).
- **La pausa pedida no se cumple**: no depende de las palabras del prompt; mídela con `palabras_toma.py` (de fin a inicio). Con acción de objeto en la primera frase sale más larga.
- **Alucina voz o guion al final**: acortar el margen tras la última palabra («después de la última palabra nadie vuelve a hablar: solo ambiente»).
- **La clave no se lee**: `ELEVENLABS_API_KEY` y `MAGNIFIC_API_KEY` son variables de usuario (abre una terminal nueva tras `setx`); `GEMINI_API_KEY` va en `.env`. `verificar_instalacion.py` lo comprueba sin imprimirlas.

## Sistema local de análisis (llama.cpp + Qwen3-VL)
- **El 32B va lentísimo (prefill de ~80 tokens/s)**: no forzar `-ngl 99`. Con 24 GB y el 32B, la VRAM se llena y Windows vuelca a memoria compartida. Los scripts ya no fuerzan las capas, usan caché de 8 bits
  (`-ctk q8_0 -ctv q8_0` con `-fa on`) y contexto de 8-16 K; así el prefill va a ~700 tokens/s.
- **No cabe el 32B**: usar el 8B (`--modelo`/`--mmproj`) o cerrar lo que use VRAM; ComfyUI y llama-server no deben usar la GPU a la vez.
- **Las respuestas son malas**: pregunta cerrado (SI/NO) y no en abierto; pon la imagen primero; recorta a resolución nativa la zona delicada; no te fíes de la confianza del modelo en manos/objetos; pregunta por la oclusión.
- **«Anda» o «boca abierta» fallan**: quién habla se decide con el audio; el movimiento de personajes, con la cámara medida y la tira densa.
- **Whisper tarda**: corre en CPU (~30 s por clip corto) y deja caché (`T##.palabras_whisper.json`).
- **llama-server se queda vivo**: cada script lo cierra al terminar; si no, `taskkill /IM llama-server.exe /F`.

## ComfyUI
- **No arranca y el error acaba en `triton`/«Windows Kits\10\Include»**: faltan el Windows SDK y/o las Build Tools de C++. `winget install Microsoft.WindowsSDK.10.0.22621` y las Build Tools con el workload de C++; como último recurso, `pip uninstall triton` en el python de ComfyUI (se pierden SageAttention y nodos que lo usen).
- **Error de memoria al escalar clips de 720p (Seedance)**: bajar `per_batch` a 2 para anchos de 500 px o más (ya lo hace `escalar_comfy.py`).

## ffmpeg y vídeo
- **`ffmpeg -ss <duración exacta>` no devuelve fotograma**: el último fotograma está por debajo de la duración del contenedor; usa `--fin` un poco menor (p. ej. 9,9 en un clip de 10 s).
- **Medidas de audio**: pausa = inicio de la palabra siguiente menos FIN de la anterior.

## Entorno de Claude en Windows
- Si las herramientas de shell de Claude fallan con EPERM sobre carpetas temporales, usar la terminal del panel y scripts `.ps1`. Node no está instalado: todo lo que hace falta está en Python.
- PowerShell 5.1 estropea las comillas de un JSON pasado como argumento a un programa nativo: usar un script de Python o escapar las comillas.

## Datos y seguridad
- Nunca imprimir una clave; `verificar_instalacion.py` solo dice si está definida.
- Nada se borra en `APROBADOS_1080/`: lo retirado va a `_retirados/`.
