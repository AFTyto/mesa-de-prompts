r"""Mide, para cada plano de una carpeta, el color medio (a*, b* en Lab) de sus NEUTROS (claros y poco saturados) y de su MADERA/paredes
calidas (a*>8, b*>12), y lo compara con el mismo plano de la carpeta de referencia (el fotograma original). Sirve para decidir que planos
desentonan antes de aplicar igualar_neutros.py. No modifica nada.

uso (desde la carpeta del proyecto):
  python medir_vecinos.py --dir TOMAS/APROBADAS --ref STILLS/inicios [--prefijo T] [--n 13] [--ext-ref .png]
Salida: una fila por plano con a*/b* de neutros y madera (plano | original | diferencia)."""
import argparse
import pathlib

import numpy as np
from PIL import Image
from skimage import color

ap = argparse.ArgumentParser()
ap.add_argument("--dir", required=True)
ap.add_argument("--ref", required=True)
ap.add_argument("--prefijo", default="T")
ap.add_argument("--n", type=int, default=13)
ap.add_argument("--ext-ref", default=".png")
a = ap.parse_args()


def medir(p):
    im = Image.open(p).convert("RGB")
    im.thumbnail((360, 640))
    L = color.rgb2lab(np.asarray(im) / 255.0)
    c = np.hypot(L[..., 1], L[..., 2])
    neu = (L[..., 0] > 60) & (c < 12)
    mad = (L[..., 1] > 8) & (L[..., 2] > 12) & (L[..., 0] > 35) & (L[..., 0] < 85)

    def m(mask):
        return (float(L[..., 1][mask].mean()), float(L[..., 2][mask].mean()), float(mask.mean())) if mask.sum() > 200 else (np.nan, np.nan, 0.0)
    return m(neu), m(mad)


print(f"{'plano':6} {'NEUTROS a/b (plano | orig | dif)':44} {'MADERA a/b (plano | orig | dif)'}")
for i in range(1, a.n + 1):
    t = f"{a.prefijo}{i:02d}"
    pd = pathlib.Path(a.dir) / f"{t}.png"
    pr = pathlib.Path(a.ref) / f"{t}{a.ext_ref}"
    if not pd.exists() or not pr.exists():
        print(t, "falta fichero")
        continue
    (na, nb, nf), (ma, mb, mf) = medir(pd)
    (ra, rb, rf), (qa, qb, qf) = medir(pr)
    print(f"{t:6} {na:5.1f}/{nb:5.1f} | {ra:5.1f}/{rb:5.1f} | {na-ra:+5.1f}/{nb-rb:+5.1f}      "
          f"{ma:5.1f}/{mb:5.1f} | {qa:5.1f}/{qb:5.1f} | {ma-qa:+5.1f}/{mb-qb:+5.1f}  (madera {mf*100:.0f}% | {qf*100:.0f}%)")
