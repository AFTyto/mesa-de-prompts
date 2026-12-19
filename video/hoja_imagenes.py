"""Hoja de contacto de imágenes sueltas, con rótulo: para mirar de una vez los frames de una tanda.

Sirve para lo que hay que mirar antes de generar o de gastar: los 11 fotogramas aprobados de un vídeo,
las variantes de un swap, los packs generados. No mide nada: es la hoja para abrir y comprobar que lo
que va a entrar en el motor es lo que se aprobó (ropa, encuadre, cuántas personas, qué hay en cuadro).

Uso:
    # una tanda entera, por patrón (con {t}):
    python <repo>/herramientas/video/hoja_imagenes.py --patron "TOMAS/PRODUCTO/{t}_producto_v1.png" \
        --tomas T01 T02 T03 --columnas 4 --ancho 300 --salida STILLS/hoja_frames.jpg

    # o una lista de ficheros:
    python <repo>/herramientas/video/hoja_imagenes.py --imagenes CAST/esposa_front.png CAST/marido_front.png

Rótulo de cada cuadro: --etiquetas "a|b|c" (una por imagen) o, con --patron, el id de la toma.
"""
import argparse
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--patron", help="patrón de fichero con {t} y {v}")
ap.add_argument("--tomas", nargs="*", help="ids a los que aplicar el patrón")
ap.add_argument("--imagenes", nargs="*", help="lista directa de ficheros")
ap.add_argument("--v", default="1")
ap.add_argument("--columnas", type=int, default=4)
ap.add_argument("--ancho", type=int, default=320, help="ancho de cada cuadro en px (default 320)")
ap.add_argument("--salida", default="STILLS/hoja_imagenes.jpg")
a = ap.parse_args()

items = []
if a.patron and a.tomas:
    for t in a.tomas:
        p = Path(a.patron.format(t=t, v=a.v))
        alt = Path("_mesa_local/media") / p
        if p.is_file():
            items.append((t, p))
        elif alt.is_file():
            items.append((t, alt))
        else:
            print("falta:", p)
for s in (a.imagenes or []):
    items.append((Path(s).stem, Path(s)))
if not items:
    raise SystemExit("no hay imágenes (usa --patron con --tomas o --imagenes)")

# los .mp4 se muestrean en su segundo 0,2 para poder usar la hoja también con clips
def a_png(p):
    out = Path("STILLS/_hoja_tmp") / (p.stem + ".png")
    out.parent.mkdir(parents=True, exist_ok=True)
    if p.suffix.lower() in (".mp4", ".mov", ".mkv"):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "0.2", "-i", str(p), "-frames:v", "1", str(out)], check=True)
    else:
        out = p
    return out

W, H = a.ancho, int(a.ancho * 16 / 9)
cols = max(1, a.columnas)
rows = (len(items) + cols - 1) // cols
BAR = max(24, H // 20)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", BAR - 8)
except Exception:
    font = ImageFont.load_default()

sheet = Image.new("RGB", (cols * (W + 8) + 8, rows * (H + BAR + 8) + 8), (10, 10, 10))
dr = ImageDraw.Draw(sheet)
for i, (label, p) in enumerate(items):
    im = Image.open(a_png(p)).convert("RGB")
    im.thumbnail((W, H))
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    r, c = divmod(i, cols)
    x, y = c * (W + 8) + 8, r * (H + BAR + 8) + 8
    sheet.paste(canvas, (x, y))
    dr.rectangle([x, y + H, x + W, y + H + BAR], fill=(24, 24, 24))
    dr.text((x + 6, y + H + 4), str(label), fill=(235, 235, 235), font=font)

out = Path(a.salida)
out.parent.mkdir(parents=True, exist_ok=True)
sheet.save(str(out), quality=92)
print("hoja:", out, "| imágenes:", len(items), "|", sheet.size[0], "x", sheet.size[1])
