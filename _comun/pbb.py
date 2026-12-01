"""Ayudas comunes de las herramientas PBB (Creative). Se importa desde cada herramienta con:
    sys.path.insert(0, <carpeta herramientas/_comun>); from pbb import PROY, salida

PROY    = carpeta del proyecto donde se trabaja (por defecto, el directorio actual; se puede fijar con la variable PBB_PROYECTO).
salida  = carpeta donde cada herramienta deja sus resultados: <PROY>/_salidas/<area>/ (se crea sola).
Regla: las herramientas nunca escriben dentro de herramientas/; leen y escriben en el proyecto desde el que se lanzan.
"""
import os
from pathlib import Path

PROY = Path(os.environ.get("PBB_PROYECTO") or os.getcwd()).resolve()
REPO = Path(__file__).resolve().parents[2]
COMFY = os.environ.get("COMFY_API", "http://127.0.0.1:8188")


def salida(area: str, *sub: str) -> Path:
    p = PROY / "_salidas" / area
    for s in sub:
        p = p / s
    p.mkdir(parents=True, exist_ok=True)
    return p


def tc(t: float, fps: int = 24) -> str:
    f = round(t * fps)
    return f"{f // (fps * 3600):02d}:{f // (fps * 60) % 60:02d}:{f // fps % 60:02d}:{f % fps:02d}"


def sec(timecode: str, fps: int = 24) -> float:
    h, m, s, f = map(int, timecode.split(":"))
    return h * 3600 + m * 60 + s + f / fps
