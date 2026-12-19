"""Tira de revisión de una TOMA generada: el fotograma base | la toma en los segundos del acting.

Sirve para mirar, de un vistazo y en una sola imagen: el fotograma aprobado (la imagen 1 que se
pasó al motor) | la toma generada en los momentos que mandan los tiempos del acting (habla, entra,
transferencia, trago...). Es lo que hay que abrir antes de decir «esta toma funciona» o de reintentar.

Uso (desde la carpeta del proyecto, p. ej. trabajo/videos/cayenne/V28/):
    python ../../../../herramientas/video/tira_toma.py TAKES/T01_v1.mp4 \
        --base TOMAS/APROBADAS/S_T01.png --segundos 0.1,1.2,2.0,2.6,3.0,3.4,3.9,4.4,4.8 \
        --etiquetas "habla|baja|remueve|entra|handoff|mastica|traga|bebe" --alto 400

- `--base` es opcional: sin él, solo la toma.
- `--dos <mp4>` añade los mismos segundos de otro vídeo (la referencia, u otra versión de la toma).
- `--etiquetas` con `|` entre etiquetas, una por segundo; sin ella salen los segundos.
- Salida: STILLS/tiras/<toma>_tira.jpg (o la que se pase con `--salida`). Imprime la ruta.
"""
import argparse
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("toma", help="mp4 de la toma generada")
ap.add_argument("--base", help="fotograma aprobado que se pasó como imagen 1 (opcional)")
ap.add_argument("--dos", help="segundo vídeo, con los mismos segundos (la referencia u otra versión)")
ap.add_argument("--segundos", default="0.1,0.5,1.0,1.5,2.0,2.5,3.0,3.5,4.0", help="segundos a extraer, separados por comas")
ap.add_argument("--etiquetas", help="etiquetas separadas por | para el pie de cada cuadro de la toma")
ap.add_argument("--alto", type=int, default=400, help="alto de cada cuadro en px (default 400)")
ap.add_argument("--salida", help="ruta de la tira (default STILLS/tiras/<toma>_tira.jpg)")
a = ap.parse_args()

PROY = Path.cwd()
seg = [float(s) for s in a.segundos.split(",") if s.strip()]
lab_toma = (a.etiquetas.split("|") if a.etiquetas else [f"{s:g}s" for s in seg])
if len(lab_toma) != len(seg):
    sys.exit("las etiquetas no coinciden con los segundos (%d vs %d)" % (len(lab_toma), len(seg)))

alto = a.alto
ancho = int(round(alto * 9 / 16))
tmp = PROY / "STILLS" / "_tira_tmp"
if tmp.exists():
    for viejo in tmp.iterdir():
        viejo.unlink()
tmp.mkdir(parents=True, exist_ok=True)

def run(cmd):
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + cmd, check=True)

def frame(src, t, out):
    run(["-ss", str(t), "-i", str(src), "-frames:v", "1", str(out)])

cols = []
if a.base:
    p = tmp / "z_base.png"
    run(["-i", str(a.base), str(p)])
    cols.append(("BASE aprobada", p))
for i, s in enumerate(seg):
    p = tmp / ("z_t%02d.png" % i)
    frame(a.toma, s, p)
    cols.append(("%s  %gs" % (lab_toma[i], s), p))
if a.dos:
    for i, s in enumerate(seg):
        p = tmp / ("z_r%02d.png" % i)
        frame(a.dos, s, p)
        cols.append(("REF %gs" % s, p))

BAR = max(26, alto // 14)
try:
    font = ImageFont.truetype(str(Path("C:/Windows/Fonts/arialbd.ttf")), BAR - 8)
except Exception:
    font = ImageFont.load_default()

strip = Image.new("RGB", (ancho * len(cols), alto + BAR), (12, 12, 12))
d = ImageDraw.Draw(strip)
for i, (label, path) in enumerate(cols):
    im = Image.open(path).convert("RGB")
    im.thumbnail((ancho, alto))
    canvas = Image.new("RGB", (ancho, alto), (0, 0, 0))
    canvas.paste(im, ((ancho - im.width) // 2, (alto - im.height) // 2))
    strip.paste(canvas, (i * ancho, 0))
    d.rectangle([i * ancho, alto, (i + 1) * ancho - 1, alto + BAR], fill=(24, 24, 24))
    d.text((i * ancho + 6, alto + 4), label, fill=(235, 235, 235), font=font)

salida = Path(a.salida) if a.salida else PROY / "STILLS" / "tiras" / (Path(a.toma).stem + "_tira.jpg")
salida.parent.mkdir(parents=True, exist_ok=True)
strip.save(str(salida), quality=92)
print("tira:", salida, "| cuadros:", len(cols), "|", strip.size[0], "x", strip.size[1])
