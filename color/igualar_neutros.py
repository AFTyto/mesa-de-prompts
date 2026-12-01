r"""Igualar el BALANCE DE BLANCOS de un plano con el de sus vecinos (segundo paso del color: despues de igualar cada plano a su original con
igualar_color.py, se retoca el plano que desentona para que case con los planos de su lado).

Mide el color medio de los NEUTROS (pixeles claros y de poca croma: escritorios, separadores, paredes blancas) de las imagenes de referencia y
del plano, y desplaza a*/b* (Lab) del plano la diferencia, con un tope. Los neutros se mueven del todo; los colores saturados (piel, madera,
rojo de las pantallas) solo en parte, para que no cambien de tono. No toca la luminosidad, ni los contornos, ni mete grano.

uso (desde la carpeta del proyecto):
  python igualar_neutros.py --imagen T13.png --vecinos T11.png T12.png --salida T13_vecinos.png [--tope 8] [--protege 0.35]
Imprime a*/b* medios de los neutros antes y despues."""
import argparse

import numpy as np
from PIL import Image
from skimage import color

ap = argparse.ArgumentParser()
ap.add_argument("--imagen", required=True)
ap.add_argument("--vecinos", nargs="+", required=True)
ap.add_argument("--salida", required=True)
ap.add_argument("--tope", type=float, default=8.0, help="maximo desplazamiento de a*/b* (unidades Lab)")
ap.add_argument("--protege", type=float, default=0.35, help="fraccion del desplazamiento que reciben los colores saturados (0 a 1)")
ap.add_argument("--lmin", type=float, default=60.0, help="luminosidad minima de un pixel neutro")
ap.add_argument("--croma", type=float, default=12.0, help="croma maxima de un pixel neutro")
ap.add_argument("--banda", nargs=2, type=float, help="mide la franja vertical y0 y1 (0 a 1) en vez de los neutros, p. ej. --banda 0.22 0.46")
ap.add_argument("--claros", action="store_true", help="con --banda: mide y corrige solo las LUCES (L > --lmin), para quitar un tinte que solo aparece en los brillos")
ap.add_argument("--banda-vecinos", nargs=2, type=float, help="franja de los vecinos si es distinta a la del plano (misma pared en otro encuadre)")
a = ap.parse_args()


def lab(p):
    return color.rgb2lab(np.asarray(Image.open(p).convert("RGB")) / 255.0)


def neutros(L, banda=None):
    c = np.hypot(L[..., 1], L[..., 2])
    banda = banda or a.banda
    if banda:   # medir TODA una franja horizontal (p. ej. una pared de madera) en vez de solo los neutros
        h = L.shape[0]
        m = np.zeros(L.shape[:2], bool)
        m[int(banda[0] * h):int(banda[1] * h)] = True
        m &= L[..., 0] > (a.lmin if a.claros else 20)
    else:
        m = (L[..., 0] > a.lmin) & (c < a.croma)
    return m, (L[..., 1][m].mean(), L[..., 2][m].mean(), int(m.sum()))


L = lab(a.imagen)
m, (a0, b0, n0) = neutros(L)
refs = [neutros(lab(v), a.banda_vecinos)[1] for v in a.vecinos]
tot = sum(r[2] for r in refs)
ar = sum(r[0] * r[2] for r in refs) / tot
br = sum(r[1] * r[2] for r in refs) / tot
da = float(np.clip(ar - a0, -a.tope, a.tope))
db = float(np.clip(br - b0, -a.tope, a.tope))
croma = np.hypot(L[..., 1], L[..., 2])
peso = a.protege + (1 - a.protege) * np.clip(1 - croma / 40.0, 0, 1)   # neutros 1.0; muy saturados -> --protege
peso = peso * np.clip((L[..., 0] - 10.0) / 35.0, 0, 1)   # las sombras casi no cambian de tono (evita virados verdosos en los negros)
if a.claros:
    peso = peso * np.clip((L[..., 0] - (a.lmin - 10.0)) / 15.0, 0, 1)
L2 = L.copy()
L2[..., 1] += da * peso
L2[..., 2] += db * peso
out = np.clip(color.lab2rgb(L2), 0, 1)
Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(a.salida)
_, (a1, b1, _) = neutros(L2)
print(f"neutros del plano: a*={a0:.1f} b*={b0:.1f} ({n0} px)  |  vecinos: a*={ar:.1f} b*={br:.1f}")
print(f"desplazamiento aplicado: da={da:+.1f} db={db:+.1f}  ->  neutros ahora a*={a1:.1f} b*={b1:.1f}")
