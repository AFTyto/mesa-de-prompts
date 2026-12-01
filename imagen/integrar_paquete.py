r"""Integra un paquete nitido (salida de retoque_paquete_zoom.py) en la escena: iguala enfoque, grano, negro y color
de la zona que lo rodea, y le anade sombra de contacto, oclusion en los bordes y luz lateral. No toca el diseno
ni el texto: solo la forma en que se ve (suavizado minimo, grano, tono y sombras).

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\imagen\integrar_paquete.py --base A_v1.png --box X0 Y0 W H --crop-out DIR/K_crop_out.png \
        --pack X0 Y0 X1 Y1 --out A_v3.png [--feather 40] [--luz izq|der|arriba] [--blur-k 0.85]

--box   : el mismo recuadro (3:4) que se uso en retoque_paquete_zoom.py crop.
--pack  : caja del paquete DENTRO del recuadro (px del recorte), mirando la imagen; basta aproximada.
Mide en la zona sin paquete del recorte original: la nitidez (energia de alta frecuencia), el ruido (grano), el
punto negro y el color medio, y los aplica al paquete nuevo. Imprime los valores medidos.
"""
import argparse

import cv2
import numpy as np
from PIL import Image


def luma(a):
    return cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32)


def hp(l, s=1.2):
    return l - cv2.GaussianBlur(l, (0, 0), s)


def rrect(h, w, box, rad):
    m = np.zeros((h, w), np.uint8)
    x0, y0, x1, y1 = box
    cv2.rectangle(m, (x0 + rad, y0), (x1 - rad, y1), 255, -1)
    cv2.rectangle(m, (x0, y0 + rad), (x1, y1 - rad), 255, -1)
    for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad), (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
        cv2.circle(m, (cx, cy), rad, 255, -1)
    return m.astype(np.float32) / 255.0


ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True)
ap.add_argument("--box", type=int, nargs=4, required=True)
ap.add_argument("--crop-out", required=True)
ap.add_argument("--pack", type=int, nargs=4, required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--feather", type=int, default=40)
ap.add_argument("--luz", default="izq", choices=["izq", "der", "arriba"])
ap.add_argument("--blur-k", type=float, default=0.85, help="fraccion del desenfoque medido que se aplica al paquete")
ap.add_argument("--semilla", type=int, default=7)
a = ap.parse_args()

x0, y0, w, h = a.box
base = np.array(Image.open(a.base).convert("RGB"))
O = base[y0:y0 + h, x0:x0 + w].copy()
N = cv2.resize(np.array(Image.open(a.crop_out).convert("RGB")), (w, h), interpolation=cv2.INTER_AREA)
rng = np.random.default_rng(a.semilla)

m_pack = rrect(h, w, a.pack, 26)
nonpack = cv2.dilate((m_pack > 0.5).astype(np.uint8), np.ones((51, 51), np.uint8)) == 0

# 1) enfoque: sigma que iguala la energia de alta frecuencia fuera del paquete
LO, LN = luma(O), luma(N)
eO = hp(LO)[nonpack].std()
best, bs = 9e9, 0.0
for s in np.arange(0.0, 3.01, 0.1):
    Ls = cv2.GaussianBlur(LN, (0, 0), s) if s > 0 else LN
    e = abs(hp(Ls)[nonpack].std() - eO)
    if e < best:
        best, bs = e, float(s)
sig = bs
Nb = N.astype(np.float32)
if sig > 0:
    Nb_bg = cv2.GaussianBlur(Nb, (0, 0), sig)
    Nb_pk = cv2.GaussianBlur(Nb, (0, 0), max(0.01, sig * a.blur_k))
    mm = cv2.GaussianBlur(m_pack, (0, 0), 3)[..., None]
    Nb = Nb_pk * mm + Nb_bg * (1 - mm)

# 2) negro y color: igualar el punto negro y la media de la zona sin paquete
Lc = luma(np.clip(Nb, 0, 255).astype(np.uint8))
pO, pN = np.percentile(LO[nonpack], 2), np.percentile(Lc[nonpack], 2)
Nb = Nb + (pO - pN)
mO = O[nonpack].reshape(-1, 3).mean(0)
mN = np.clip(Nb, 0, 255)[nonpack].reshape(-1, 3).mean(0)
Nb = Nb + (mO - mN) * 0.9

# 3) luz y sombras
mm_in = m_pack[..., None]
gx = np.linspace(1.0, 0.0, w)[None, :] if a.luz == "izq" else (np.linspace(0.0, 1.0, w)[None, :] if a.luz == "der" else np.linspace(1.0, 0.0, h)[:, None])
grad = np.broadcast_to(gx, (h, w))
luz = 0.90 + 0.16 * grad  # 1.06 donde da la luz, 0.90 en la otra punta
Nb = Nb * (1 + (luz[..., None] - 1) * mm_in)
# oclusion en el borde interior del paquete
edge = np.clip(m_pack - cv2.GaussianBlur(cv2.erode(m_pack, np.ones((9, 9), np.uint8)), (0, 0), 6), 0, 1)
Nb = Nb * (1 - 0.18 * edge[..., None])
# sombra de contacto suave fuera del paquete (la luz entra por el lado contrario)
dx = 14 if a.luz == "izq" else -14
sh = cv2.warpAffine(m_pack, np.float32([[1, 0, dx], [0, 1, 18]]), (w, h))
sh = cv2.GaussianBlur(sh, (0, 0), 14) * (1 - m_pack)
Nb = Nb * (1 - 0.40 * sh[..., None])

# 4) grano: igualar el ruido medido fuera del paquete
def ruido(L):
    med = cv2.medianBlur(np.clip(L, 0, 255).astype(np.uint8), 5).astype(np.float32)
    r = (L - med)
    g = cv2.GaussianBlur(np.abs(cv2.Sobel(L, cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(L, cv2.CV_32F, 0, 1)), (0, 0), 3)
    liso = nonpack & (g < np.percentile(g[nonpack], 40))
    return r[liso].std()


nO = ruido(LO)
nN = ruido(luma(np.clip(Nb, 0, 255).astype(np.uint8)))
add = float(np.sqrt(max(nO ** 2 - nN ** 2, 0.0)))
gr = rng.normal(0, add, (h, w)).astype(np.float32)
gr = cv2.GaussianBlur(gr, (0, 0), 0.6) * (add / max(gr.std(), 1e-6))
cr = cv2.GaussianBlur(rng.normal(0, add * 0.5, (h, w, 3)).astype(np.float32), (0, 0), 0.8)
Nb = Nb + gr[..., None] + cr * 0.4
Nout = np.clip(Nb, 0, 255).astype(np.uint8)

# 5) pegar con borde suave
f = a.feather
mask = np.zeros((h, w), np.float32)
mask[f:h - f, f:w - f] = 1.0
mask = cv2.GaussianBlur(mask, (0, 0), f / 2.5)[..., None]
res = base.copy()
res[y0:y0 + h, x0:x0 + w] = (Nout * mask + O * (1 - mask)).astype(np.uint8)
Image.fromarray(res).save(a.out)
print(f"enfoque: sigma={sig:.1f} (energia escena {eO:.2f}) | ruido escena {nO:.2f}, paquete {nN:.2f}, grano anadido {add:.2f} | "
      f"negro {pO:.0f} vs {pN:.0f} | media dRGB {np.round(mO - mN, 1)}")
print("guardado", a.out)
