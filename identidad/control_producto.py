"""Control de la PASADA DE PRODUCTO (cambiar el producto del original por el nuestro) en tomas ya swappeadas.

Mide tres cosas por toma:
1. QUE NO SE TOCO A LA GENTE: las caras del resultado contra las caras de su base (el swap aprobado). Tienen que
   salir identicas (>= 0,60) y en el mismo numero y sitio. Si baja, el modelo rehizo a la persona: se rechaza.
2. QUE EL PRODUCTO CAMBIO DE VERDAD: fraction de pixeles en la banda de rojo cayena (matiz 0-12 o 168-179,
   saturacion alta) antes y despues. Subir es la senal de que el paquete ya es del color de marca.
3. EL TEXTO DEL PAQUETE: recorte ampliado de la mayor mancha roja del cuadro, para LEER el texto a zoom (Nano
   rompe la letra pequeña: "salud" -> "solud"). Se mira, no se mide.

Lee las tarjetas de la mesa (que son las que dicen de donde sale cada toma).

Uso (desde el directorio del proyecto):
    python ../../../../herramientas/identidad/control_producto.py --tarjetas "P_T*" --v 1
Opciones: --tarjetas, --v, --base-dir/--base-patron ("{t}_swap_v{v}.png") y --base (version del swap),
--out-dir/--out-patron ("{t}_producto_v{v}.png"), --json, --tira, --zoom.

Salida: tabla por consola con FLAG, <json> (_mesa_local/control_producto.json), tira base | resultado
(_mesa_local/mirar_producto.jpg) y zoom de la zona del paquete (_mesa_local/zoom_pack.jpg).
"""
import argparse
import json
import pathlib
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "referencia"))
from censo_identidades import detector, modelo  # noqa: E402
from censo_identidades import caras as caras_de  # noqa: E402
from censo_identidades import sim, vector  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--tarjetas", default="P_T*")
ap.add_argument("--v", type=int, default=1)
ap.add_argument("--base-dir", default="TOMAS/SWAP")
ap.add_argument("--base-patron", default="{t}_swap_v{v}.png")
ap.add_argument("--base", type=int, default=1)
ap.add_argument("--out-dir", default="TOMAS/PRODUCTO")
ap.add_argument("--out-patron", default="{t}_producto_v{v}.png")
ap.add_argument("--json", default="_mesa_local/control_producto.json")
ap.add_argument("--tira", default="_mesa_local/mirar_producto.jpg")
ap.add_argument("--zoom", default="_mesa_local/zoom_pack.jpg")
a = ap.parse_args()

W, H = 720, 1280
det = detector()
rec = cv2.FaceRecognizerSF.create(modelo("sface"), "")


def load(p):
    for base in ("", "_mesa_local/media/"):
        q = pathlib.Path(base) / str(p)
        if q.is_file():
            im = cv2.imread(str(q))
            if im is not None:
                return cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
    return None


def mask_roja(im):
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    return (((hsv[..., 0] <= 12) | (hsv[..., 0] >= 168)) & (hsv[..., 1] > 110) & (hsv[..., 2] > 60))


def mayor_mancha(im):
    m = (mask_roja(im).astype(np.uint8)) * 255
    n, labs, stats, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)))
    if n < 2:
        return None
    i = int(np.argmax(stats[1:, cv2.CC_STAT_AREA])) + 1
    x, y, w, h, area = stats[i]
    return [int(x), int(y), int(w), int(h), int(area)]


def firmas(im):
    out = []
    for f in sorted(caras_de(det, im), key=lambda c: -(c[2] * c[3])):
        try:
            out.append((vector(rec, im, f), f))
        except Exception:
            pass
    return out


rows, pares, zooms = [], [], []
for f in sorted(pathlib.Path("_mesa_local/items").glob(a.tarjetas + ".json")):
    t = f.stem.split("_", 1)[-1]
    before = load(pathlib.Path(a.base_dir) / a.base_patron.format(t=t, v=a.base))
    after = load(pathlib.Path(a.out_dir) / a.out_patron.format(t=t, v=a.v))
    if before is None or after is None:
        print("%s: falta material" % t)
        continue
    fb, fa = firmas(before), firmas(after)
    cruz = [max((sim(rec, x[0], y[0]) for y in fa), default=0.0) for x in fb]
    cruz = [0.0 if s is None else float(s) for s in cruz]   # sim() devuelve float32: json no lo serializa
    deltas = []
    for (_, fx), (_, fy) in zip(fb, fa):
        ax, ay, aw = fx[0], fx[1], fx[2]
        bx, by, bw = fy[0], fy[1], fy[2]
        deltas.append([float(round((bx - ax) / W, 4)), float(round((by - ay) / H, 4)), float(round((bw - aw) / W, 4))])
    rb, ra = float(mask_roja(before).mean()), float(mask_roja(after).mean())
    zona = mayor_mancha(after)
    flag = []
    if len(fa) != len(fb):
        flag.append("numero de caras cambiado %d->%d" % (len(fb), len(fa)))
    for s in cruz:
        if s < 0.60:
            flag.append("una cara NO es la misma (%.2f)" % s)
    if ra < rb:
        flag.append("la senal de rojo BAJA (%.3f->%.3f)" % (rb, ra))
    rows.append({"t": t, "caras_antes": len(fb), "caras_despues": len(fa),
                 "cara_a_cara": [round(s, 3) for s in cruz], "deltas": deltas,
                 "rojo_antes": round(rb, 4), "rojo_despues": round(ra, 4), "pack_zona": zona,
                 "flag": " | ".join(flag)})
    print("%-5s caras %d->%d  cara a cara %s  rojo %.3f -> %.3f  zona %s %s" % (
        t, len(fb), len(fa), [round(s, 2) for s in cruz], rb, ra, zona, ("*** " + rows[-1]["flag"]) if flag else ""))
    pares.append((t, before, after))
    if zona:
        x, y, w, h, area = zona
        pad = int(max(w, h) * 0.25)
        zooms.append((t, after[max(0, y - pad):min(H, y + h + pad), max(0, x - pad):min(W, x + w + pad)]))

pathlib.Path(a.json).parent.mkdir(parents=True, exist_ok=True)
with pathlib.Path(a.json).open("w", encoding="utf-8") as fh:
    json.dump(rows, fh, ensure_ascii=False, indent=1)
print("\nsin flag:", sum(1 for r in rows if not r["flag"]), "de", len(rows))

if pares:
    cw, ch = 360, 640
    sheet = Image.new("RGB", (2 * (cw + 8) + 12, len(pares) * (ch + 26) + 12), (10, 10, 10))
    dr = ImageDraw.Draw(sheet)
    for i, (t, im1, im2) in enumerate(pares):
        for j, im in enumerate((im1, im2)):
            pil = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)).resize((cw, ch))
            x, y = 6 + j * (cw + 8), 6 + i * (ch + 26)
            sheet.paste(pil, (x, y))
            if j == 0:
                dr.text((6, y + ch + 6), "%s   base v%d | producto v%d" % (t, a.base, a.v), fill=(255, 255, 0))
    pathlib.Path(a.tira).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(a.tira, quality=92)
    print("tira:", a.tira)

if zooms:
    cw = 470
    minis = [(t, cv2.resize(c, (cw, int(c.shape[0] * cw / c.shape[1])))) for t, c in zooms]
    per, Hh = 3, max(m[1].shape[0] for m in minis)
    rowsn = (len(minis) + per - 1) // per
    sheet = Image.new("RGB", (per * (cw + 10) + 12, rowsn * (Hh + 26) + 12), (10, 10, 10))
    dr = ImageDraw.Draw(sheet)
    for i, (t, im) in enumerate(minis):
        pil = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
        x, y = 6 + (i % per) * (cw + 10), 6 + (i // per) * (Hh + 26)
        sheet.paste(pil, (x, y))
        dr.text((x + 2, y + Hh + 6), "%s - zona del paquete (leer el texto)" % t, fill=(255, 255, 0))
    pathlib.Path(a.zoom).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(a.zoom, quality=93)
    print("zoom del texto:", a.zoom)
