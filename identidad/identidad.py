"""Tira de identidad por toma: RETRATO | cara del fotograma base | cara del resultado, recortadas y ampliadas.

Es para juzgar a ojo si el swap de personaje ha puesto la identidad correcta. Los numeros (similitud SFace,
encuadre, censo) los da control_swap.py; esto es lo que se le ensena al director.

Uso (desde el directorio del proyecto):
    python ../../../../herramientas/identidad/identidad.py --tarjetas "S_T*" --v 1 --nombre caras_swap
Opciones: --tarjetas (glob de _mesa_local/items), --v, --solo T02 T03, --swap-dir/--swap-patron,
--base-dir/--base-patron y --base, --retrato-patron "res/", --ancho (recorte, por defecto 300), --nombre.

Salida: _mesa_local/<nombre>.jpg (una fila por toma: retrato(s), caras del base, caras del resultado) y por
consola cuantas tomas y columnas hay.
"""
import argparse
import json
import pathlib
import sys

import cv2
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "referencia"))
from censo_identidades import detector  # noqa: E402
from censo_identidades import caras as caras_de  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--tarjetas", default="S_T*")
ap.add_argument("--v", type=int, default=1)
ap.add_argument("--solo", nargs="*", help="T02 T03")
ap.add_argument("--swap-dir", default="TOMAS/SWAP")
ap.add_argument("--swap-patron", default="{t}_swap_v{v}.png")
ap.add_argument("--base-dir", default="TOMAS/LIMPIOS")
ap.add_argument("--base-patron", default="{t}_limpio_{v}.png")
ap.add_argument("--base", default="v3")
ap.add_argument("--retrato-patron", default="res/")
ap.add_argument("--ancho", type=int, default=300)
ap.add_argument("--nombre", default="caras_swap")
a = ap.parse_args()

W, H = 720, 1280
det = detector()
CROP = a.ancho


def load(p):
    for base in ("", "_mesa_local/media/"):
        q = pathlib.Path(base) / str(p)
        if q.is_file():
            im = cv2.imread(str(q))
            if im is not None:
                return cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
    return None


def recorte(im, f):
    x, y, w, h = f[:4]
    cx, cy, s = x + w / 2, y + h / 2, max(w, h) * 1.9
    x0, y0 = int(max(cx - s, 0)), int(max(cy - s * 0.9, 0))
    x1, y1 = int(min(cx + s, W)), int(min(cy + s * 1.3, H))
    crop = im[y0:y1, x0:x1]
    return cv2.resize(crop, (CROP, int(CROP * (y1 - y0) / (x1 - x0))), interpolation=cv2.INTER_LANCZOS4)


def sin_cara(im):
    return cv2.resize(im, (CROP, int(CROP * H / W)))


paneles, nmax = [], 1
for f in sorted(pathlib.Path("_mesa_local/items").glob(a.tarjetas + ".json")):
    t = f.stem.split("_", 1)[-1]
    if a.solo and t not in a.solo:
        continue
    d = json.loads(f.read_text(encoding="utf-8"))
    retr = [r["path"] for r in d.get("refs", []) if r.get("path", "").startswith(a.retrato_patron)]
    ib = load(pathlib.Path(a.base_dir) / a.base_patron.format(t=t, v=a.base))
    iS = load(pathlib.Path(a.swap_dir) / a.swap_patron.format(t=t, v=a.v))
    if ib is None or iS is None:
        continue
    celdas = []
    for r in retr:
        pim = load(r)
        fc = caras_de(det, pim) if pim is not None else []
        celdas.append(("RETRATO " + pathlib.Path(r).stem, recorte(pim, fc[0]) if fc else sin_cara(pim)))
    for etiqueta, im in (("BASE %s" % a.base, ib), ("RESULTADO v%d" % a.v, iS)):
        fc = sorted(caras_de(det, im), key=lambda c: -(c[2] * c[3]))
        if not fc:
            celdas.append((etiqueta + " sin cara", sin_cara(im)))
        for i, c in enumerate(fc[:3]):
            celdas.append(("%s cara %d" % (etiqueta, i), recorte(im, c)))
    paneles.append((t, celdas))
    nmax = max(nmax, len(celdas))

CW, GAP = CROP, 8
rows_h = [max(c.shape[0] for _, c in celdas) for _, celdas in paneles]
sheet_h = 12 + sum(h + 26 for h in rows_h)
sheet = Image.new("RGB", (nmax * (CW + GAP) + 12, max(sheet_h, 20)), (10, 10, 10))
dr = ImageDraw.Draw(sheet)
y = 6
for (t, celdas), hh in zip(paneles, rows_h):
    for j, (lab, im) in enumerate(celdas):
        pil = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
        x = 6 + j * (CW + GAP)
        sheet.paste(pil, (x, y))
        dr.text((x + 3, y + pil.height + 3), lab, fill=(255, 255, 0))
    dr.text((6, y + hh + 12), t, fill=(255, 80, 80))
    y += hh + 26
out = pathlib.Path("_mesa_local") / ("%s.jpg" % a.nombre)
sheet.save(out, quality=92)
print("tira:", str(out), "| tomas:", len(paneles), "| columnas:", nmax)
