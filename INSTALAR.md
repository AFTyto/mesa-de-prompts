# Instalar la mesa de prompts (para el Claude del editor)

Si un editor te ha pegado el enlace de este repo y te pide instalar la mesa, haz esto, en orden, **sin pedirle claves** (ya las tiene en su `.env`):

1. Abre la terminal en la raíz de su repo `creative` (la que contiene `.claude/` y `trabajo/`). Si no existe `herramientas/`, clona el repo aquí:
   `git clone <URL de este repo> herramientas`
   Si ya existe `herramientas/` y no es un repo de git, **no la borres**: renómbrala a `herramientas_antigua` y clona. Si ya es este repo, ve al paso 3 con `actualizar`.
2. Comprueba que tiene Python 3.10+, git y ffmpeg (`python --version`, `git --version`, `ffmpeg -version`). Si falta ffmpeg: `winget install Gyan.FFmpeg` y reabrir la terminal.
3. Ejecuta `python herramientas/mesa.py instalar`. Instala los paquetes de Python, comprueba el modelo del escalador, prepara el escalador, excluye `herramientas/` del git de `creative`
   y crea `CLAUDE.local.md` para que tú (Claude) cargues las reglas de la mesa en cada chat. Termina con el `doctor`.
4. Si el `doctor` dice FALTA, arréglalo con lo que indica (casi siempre `pip`/ffmpeg) y repite. Las claves que falten están en `.env.example`: dile qué variable rellenar, nunca las pidas por el chat.
5. Crea su primer proyecto: `python herramientas/mesa.py nuevo V<n>` (el número lo dice el editor) y ábrelo con `python herramientas/mesa.py abrir V<n>`.
6. Lee `herramientas/artefactos/mesa_de_prompts/CLAUDE_MESA.md` y `docs/00_LEEME_PRIMERO.md`, y explícale en tres líneas cómo se trabaja.

**Actualizar más adelante:** `python herramientas/mesa.py actualizar` (la mesa avisa con un chip «Nueva actualización vX.Y.Z» en la cabecera). Trae el código, las reglas y los modelos nuevos
(descarga los que falten y borra los que ya no se usen) sin tocar los datos de los proyectos. Si la mesa estaba abierta, reiníciala.
