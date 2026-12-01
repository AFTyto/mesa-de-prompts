# 05 · Instalar y actualizar la mesa en la PC de cada editor

La mesa y sus herramientas son **un repo de git propio** que se clona como `herramientas/` dentro del repo `creative` (que ya la ignora: se añade a `.git/info/exclude`).
Lo que sí viene de `creative` y la mesa necesita es la skill `drama-ad-machine` (`gemini_run.py`, `qc.py`).

## Instalar (lo hace el Claude del editor)

El editor le pega a su Claude el enlace del repo y le dice «instala la mesa». Claude sigue `INSTALAR.md` (raíz del repo): clona en `herramientas/`, ejecuta
`python herramientas/mesa.py instalar` y deja el `doctor` en verde. Después: `python herramientas/mesa.py nuevo V<n>` y `python herramientas/mesa.py abrir V<n>`.

## Qué necesita la PC

- **Windows 10/11**, **Python 3.10+**, **git**, **ffmpeg/ffprobe 7.x** en el PATH.
- **Claves**: las que el editor ya tiene en el `.env` de `creative` (`GEMINI_API_KEY` obligatoria; `ELEVENLABS_API_KEY` y `MAGNIFIC_API_KEY` recomendadas). Nunca se piden por el chat.
- **Sin GPU especial**: el escalador usa ONNX Runtime (DirectML en Windows: AMD, NVIDIA o Intel; cae a CPU). No hay modelos locales de análisis: el criterio lo ponen Claude y el director.

## Modelos (automático)

`modelos.json` lista los modelos con su `sha256`. Los pequeños viajan en git (hoy el escalador Nomos, 1,6 MB); los grandes se descargan solos desde su `url` (Hugging Face u otra fuente).
Al actualizar, `mesa.py` descarga los modelos nuevos o cambiados y **borra los que ya no figuran**. Cambiar de escalador = editar `modelos.json`, subir la versión y publicar: todas las mesas lo reciben con `actualizar`.

## Actualizar

`python herramientas/mesa.py actualizar` (la mesa avisa con un chip «Nueva actualización vX.Y.Z» en la cabecera): `git pull`, paquetes, modelos y reglas. No toca los datos de los proyectos (`trabajo/videos/<Vxx>/_mesa_local/`).
Si hay cambios locales sin guardar en `herramientas/`, se detiene y los muestra.

## Comprobar

`python herramientas/mesa.py doctor`: Python, ffmpeg, paquetes, claves (solo que existan), modelos y versión.
