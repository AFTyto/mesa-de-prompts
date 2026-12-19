"""Tira comparativa a cuadro completo ANTES | DESPUES de dos versiones cualesquiera de unas tomas.

Sirve para cualquier fase que parte de una imagen (limpio | swap, swap | producto, version 1 | version 2).
No mide nada: es la tira para mirar.

Uso (desde el directorio del proyecto):
    python ../../../../herramientas/identidad/antes_despues.py --tomas T02 T04 \
        --antes-dir TOMAS/SWAP --antes-patron "{t}_swap_v{v}.png" \
        --despues-dir TOMAS/PRODUCTO --despues-patron "{t}_producto_v{v}.png"
Opciones: --tomas, --v (version de la derecha, por defecto 1), --v-antes (version de la izquierda), --ancho 380,
--nombre (archivo _mesa_local/<nombre>.jpg). Las rutas se resuelven tambien en _mesa_local/media.

Salida: _mesa_local/<nombre>.jpg, dos columnas por toma, con rotulo.
"""
import argparse
import pathlib

import cv2
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("--tomas", nargs="+", required=True)
ap.add_argument("--antes-dir", default="TOMAS/LIMPIOS")
ap.add_argument("--antes-patron", default="{t}_limpio_{v}.png")
ap.add_argument("--v-antes", default="v3")
ap.add_argument("--despues-dir", default="TOMAS/SWAP")
ap.add_argument("--despues-patron", default="{t}_swap_v{v}.png")
ap.add_argument("--v", type=int, default=1)
ap.add_argument("--ancho", type=int, default=380)
ap.add_argument("--etiquetas", nargs=2, default=["base", "resultado"])
ap.add_argument("--nombre", default="antes_despues")
a = ap.parse_args()

W, H = 720, 1280


def load(p):
    for base in ("", "_mesa_local/media/"):
        q = pathlib.Path(base) / str(p)
        if q.is_file():
            return cv2.imread(str(q))
    return None


paneles = []
for t in a.tomas:
    im1 = load(pathlib.Path(a.antes_dir) / a.antes_patron.format(t=t, v=a.v_antes))
    im2 = load(pathlib.Path(a.despues_dir) / a.despues_patron.format(t=t, v=a.v))
    if im1 is None or im2 is None:
        print("falta material en", t)
        continue
    paneles.append((t, im1, im2))

if not paneles:
    raise SystemExit("no hay nada que dibujar")
cw, ch = a.ancho, int(a.ancho * H / W)
sheet = Image.new("RGB", (2 * (cw + 8) + 12, len(paneles) * (ch + 26) + 12), (10, 10, 10))
dr = ImageDraw.Draw(sheet)
for i, (t, im1, im2) in enumerate(paneles):
    for j, im in enumerate((im1, im2)):
        pil = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)).resize((cw, ch))
        x, y = 6 + j * (cw + 8), 6 + i * (ch + 26)
        sheet.paste(pil, (x, y))
        if j == 0:
            dr.text((6, y + ch + 6), "%s   %s | %s" % (t, a.etiquetas[0], a.etiquetas[1]), fill=(255, 255, 0))
out = pathlib.Path("_mesa_local") / ("%s.jpg" % a.nombre)
sheet.save(out, quality=92)
print("tira:", str(out))
