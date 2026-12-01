"""Mide cuanto se parece el color de un conjunto de imagenes al de la referencia y si hay SALTOS de color entre planos consecutivos.
Metricas (todas en Lab):
  paleta        distancia entre las paletas (k-means de 6 colores) de cada plano y de su fotograma de referencia (menos = mas parecido)
  media         distancia entre el color medio del plano y el de su referencia
  salto         diferencia de color medio entre planos consecutivos; "error de salto" = |salto de la imagen - salto de la referencia|
                (0 = la imagen cambia de un plano al siguiente igual que el original; es lo que se ve como "salto de color")
uso: python medir_color.py --referencias DIR --escenas escenas.json --conjunto NOMBRE=DIR [--conjunto OTRO=DIR ...] [--sufijo-ref ""]
  escenas.json = {"ESCENA": ["id1","id2",...]} (el orden de los ids es el orden del montaje)
Salida: tabla por conjunto (media sobre todas las escenas) y <proyecto>/_salidas/color_medidas/medidas.json"""
import argparse, json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_comun"))
from pbb import salida
import numpy as np
from PIL import Image
from skimage import color

ap = argparse.ArgumentParser()
ap.add_argument("--referencias", required=True)
ap.add_argument("--escenas", required=True)
ap.add_argument("--conjunto", action="append", required=True)
ap.add_argument("--sufijo-ref", default="")
A = ap.parse_args()


def ruta(d, i, suf=""):
    for ext in (".png", ".jpg", ".jpeg"):
        p = os.path.join(d, i + suf + ext)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(os.path.join(d, i + suf))


def lab_pequena(p, w=192):
    im = Image.open(p).convert("RGB")
    im = im.resize((w, max(1, int(w * im.height / im.width))), Image.LANCZOS)
    return color.rgb2lab(np.asarray(im).astype(np.float32) / 255.0).reshape(-1, 3)


def kmeans(x, k=6, it=12, seed=0):
    rng = np.random.default_rng(seed)
    c = x[rng.choice(len(x), k, replace=False)]
    for _ in range(it):
        d = ((x[:, None, :] - c[None]) ** 2).sum(2)
        a = d.argmin(1)
        for j in range(k):
            if (a == j).any():
                c[j] = x[a == j].mean(0)
    w = np.bincount(a, minlength=k) / len(x)
    return c, w


def paleta_dist(a, b):
    ca, wa = kmeans(a)
    cb, wb = kmeans(b)
    d = np.linalg.norm(ca[:, None] - cb[None], axis=2)
    return float(0.5 * ((wa * d.min(1)).sum() + (wb * d.min(0)).sum()))


esc = json.load(open(A.escenas, encoding="utf-8"))
conjuntos = dict(c.split("=", 1) for c in A.conjunto)
res = {n: {"paleta": [], "media": [], "error_salto": [], "salto_max": []} for n in conjuntos}
for e, ids in esc.items():
    ref = [lab_pequena(ruta(A.referencias, i, A.sufijo_ref)) for i in ids]
    rm = np.array([r.mean(0) for r in ref])
    sr = np.linalg.norm(np.diff(rm, axis=0), axis=1)
    for n, d in conjuntos.items():
        dd = os.path.join(d, e) if os.path.isdir(os.path.join(d, e)) else d  # admite carpeta por escena (salida de igualar_color.py)
        img = [lab_pequena(ruta(dd, i)) for i in ids]
        im_m = np.array([x.mean(0) for x in img])
        res[n]["paleta"] += [paleta_dist(a, b) for a, b in zip(ref, img)]
        res[n]["media"] += [float(np.linalg.norm(a - b)) for a, b in zip(rm, im_m)]
        si = np.linalg.norm(np.diff(im_m, axis=0), axis=1)
        res[n]["error_salto"] += list(np.abs(si - sr))
        res[n]["salto_max"].append(float(np.abs(si - sr).max()))
print(f"{'conjunto':28} {'paleta':>8} {'media':>8} {'error salto':>12} {'peor salto':>11}   (menos = mejor)")
out = {}
for n, r in res.items():
    out[n] = {k: round(float(np.mean(v)), 2) if k != "salto_max" else round(float(np.max(v)), 2) for k, v in r.items()}
    print(f"{n:28} {out[n]['paleta']:8.2f} {out[n]['media']:8.2f} {out[n]['error_salto']:12.2f} {out[n]['salto_max']:11.2f}")
json.dump(out, open(salida("color_medidas") / "medidas.json", "w", encoding="utf-8"), indent=1)
