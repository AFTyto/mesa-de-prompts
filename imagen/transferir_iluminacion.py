r"""Transfiere la iluminacion (luminosidad, contraste y tono de color) de una imagen de referencia a otra SIN tocar la composicion:
igualacion de histograma en L (Lab) y de media/desviacion en a y b. Sirve cuando un modelo de imagen copia la escena de la referencia
en vez de solo su luz (V565 T67).

Uso: python transferir_iluminacion.py --img A.png --ref R1.png [--ref R2.png ...] --out B.png [--fuerza-l 1.0] [--fuerza-ab 0.8] [--mezcla 1.0]
Con varias referencias usa la union de sus pixeles como objetivo. --mezcla < 1 mezcla el resultado con la imagen original.
"""
import argparse

import cv2
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--img", required=True)
ap.add_argument("--ref", action="append", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--fuerza-l", type=float, default=1.0)
ap.add_argument("--fuerza-ab", type=float, default=0.8)
ap.add_argument("--mezcla", type=float, default=1.0)
a = ap.parse_args()

src = np.array(Image.open(a.img).convert("RGB"))
lab = cv2.cvtColor(src, cv2.COLOR_RGB2LAB).astype(np.float32)
refs = []
for r in a.ref:
    im = np.array(Image.open(r).convert("RGB").resize((src.shape[1] // 2, src.shape[0] // 2)))
    refs.append(cv2.cvtColor(im, cv2.COLOR_RGB2LAB).astype(np.float32).reshape(-1, 3))
ref = np.concatenate(refs, 0)

# L: igualacion de histograma
Ls = lab[..., 0].ravel()
Lr = ref[:, 0]
qs = np.linspace(0, 100, 256)
ps, pr = np.percentile(Ls, qs), np.percentile(Lr, qs)
Ln = np.interp(Ls, ps, pr).reshape(lab.shape[:2])
out = lab.copy()
out[..., 0] = lab[..., 0] * (1 - a.fuerza_l) + Ln * a.fuerza_l
# a, b: media y desviacion
for c in (1, 2):
    ms, ss = lab[..., c].mean(), lab[..., c].std() + 1e-6
    mr, sr = ref[:, c].mean(), ref[:, c].std() + 1e-6
    t = (lab[..., c] - ms) * (sr / ss) + mr
    out[..., c] = lab[..., c] * (1 - a.fuerza_ab) + t * a.fuerza_ab
res = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
if a.mezcla < 1:
    res = (res.astype(np.float32) * a.mezcla + src.astype(np.float32) * (1 - a.mezcla)).astype(np.uint8)
Image.fromarray(res).save(a.out)
print("guardado", a.out, "| L medio", round(float(lab[..., 0].mean()), 1), "->", round(float(out[..., 0].mean()), 1), "(ref", round(float(Lr.mean()), 1), ")")
