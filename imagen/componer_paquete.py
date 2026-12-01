r"""Compone el paquete REAL (packshot aprobado) sobre el paquete que salio en una imagen generada, con su misma forma,
posicion y perspectiva, la mano delante y el enfoque, grano, color y sombras de la escena. El texto del paquete
queda intacto porque no lo redibuja ningun modelo: es el packshot, deformado con una homografia.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\imagen\componer_paquete.py --base A_v1.png --packshot ENV/paquete_selvia.png \
        --src TLx TLy TRx TRy BRx BRy BLx BLy --dst TLx TLy TRx TRy BRx BRy BLx BLy --out A_v4.png \
        [--mano X0 Y0 X1 Y1] [--blur 1.1] [--grano 2.0] [--luz izq|der|arriba] [--debug DIR]

--src   : las 4 esquinas del cuerpo del paquete en el packshot (TL, TR, BR, BL), medidas con cuadricula.py.
--dst   : las 4 esquinas del paquete en la imagen base, medidas con cuadricula.py.
--mano  : recuadro donde pueden estar dedos DELANTE del paquete (se detecta el tono de piel solo ahi y se respeta).
"""
import argparse
import pathlib

import cv2
import numpy as np
from PIL import Image


def luma(a):
    return cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32)


ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True)
ap.add_argument("--packshot", required=True)
ap.add_argument("--src", type=float, nargs=8, required=True)
ap.add_argument("--dst", type=float, nargs=8, required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--mano", type=int, nargs=4)
ap.add_argument("--poly", action="append", help='contorno de dedos delante del paquete: "x,y x,y x,y ..." (repetible)')
ap.add_argument("--piel-muestra", type=int, nargs=4, help="recuadro de piel de la mano FUERA del paquete (para detectar los dedos)")
ap.add_argument("--piel-umbral", type=float, default=2.6)
ap.add_argument("--blur", type=float, default=1.1)
ap.add_argument("--grano", type=float, default=2.0)
ap.add_argument("--luz", default="izq", choices=["izq", "der", "arriba"])
ap.add_argument("--debug")
ap.add_argument("--semilla", type=int, default=7)
a = ap.parse_args()
rng = np.random.default_rng(a.semilla)

base = np.array(Image.open(a.base).convert("RGB"))
H, W = base.shape[:2]
src_img = np.array(Image.open(a.packshot).convert("RGB"))
sh, sw = src_img.shape[:2]
srcq = np.float32(a.src).reshape(4, 2)
dstq = np.float32(a.dst).reshape(4, 2)

# silueta del paquete en el packshot: oscuro y conectado, huecos rellenos
L = luma(src_img)
bw = (L < 105).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(bw, 8)
big = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
sil = (lab == big).astype(np.uint8)
cnts, _ = cv2.findContours(sil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
sil = np.zeros_like(sil)
cv2.drawContours(sil, cnts, -1, 1, -1)
sil = cv2.erode(sil, np.ones((3, 3), np.uint8))

# reducir el packshot a la escala de destino antes de deformar (evita dientes de sierra)
dw = np.linalg.norm(dstq[1] - dstq[0])
esc = min(1.0, dw / np.linalg.norm(srcq[1] - srcq[0]) * 1.5)
if esc < 1.0:
    src_s = cv2.resize(src_img, None, fx=esc, fy=esc, interpolation=cv2.INTER_AREA)
    sil_s = cv2.resize(sil.astype(np.float32), None, fx=esc, fy=esc, interpolation=cv2.INTER_AREA)
else:
    src_s, sil_s, esc = src_img, sil.astype(np.float32), 1.0
M = cv2.getPerspectiveTransform(srcq * esc, dstq)
warp = cv2.warpPerspective(src_s, M, (W, H), flags=cv2.INTER_CUBIC)
alpha = cv2.warpPerspective(sil_s, M, (W, H), flags=cv2.INTER_LINEAR)
alpha = np.clip(cv2.GaussianBlur(alpha, (0, 0), 0.8), 0, 1)
quad = np.zeros((H, W), np.uint8)
cv2.fillConvexPoly(quad, dstq.astype(np.int32), 1)
alpha = alpha * cv2.dilate(quad, np.ones((9, 9), np.uint8)).astype(np.float32)

# mano delante del paquete: piel dentro del recuadro indicado
front = np.zeros((H, W), np.float32)
if a.mano:
    mx0, my0, mx1, my1 = a.mano
    ycc = cv2.cvtColor(base, cv2.COLOR_RGB2YCrCb)
    cr, cb, yy = ycc[..., 1], ycc[..., 2], ycc[..., 0]
    if a.piel_muestra:
        # piel por distancia de Mahalanobis (en Lab) a una muestra de la propia mano, fuera del paquete:
        # separa los dedos del texto dorado del paquete viejo, que tiene otro tono y mas croma
        lab = cv2.cvtColor(base, cv2.COLOR_RGB2LAB).astype(np.float32)
        sx0, sy0, sx1, sy1 = a.piel_muestra
        muestra = lab[sy0:sy1, sx0:sx1].reshape(-1, 3)
        mu = muestra.mean(0)
        cov = np.cov(muestra.T) + np.eye(3) * 4.0
        inv = np.linalg.inv(cov)
        dif = lab.reshape(-1, 3) - mu
        d2 = np.einsum("ij,jk,ik->i", dif, inv, dif).reshape(H, W)
        piel = (d2 < a.piel_umbral ** 2).astype(np.uint8)
    else:
        hsv = cv2.cvtColor(base, cv2.COLOR_RGB2HSV)
        piel = ((cr > 133) & (cr < 180) & (cb > 75) & (cb < 128) & (yy > 70)
                & (hsv[..., 0] <= 16) & (hsv[..., 1] < 150) & (hsv[..., 2] > 110)).astype(np.uint8)
    box = np.zeros((H, W), np.uint8)
    box[my0:my1, mx0:mx1] = 1
    piel = piel * box
    piel = cv2.morphologyEx(piel, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    piel = cv2.morphologyEx(piel, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(piel, 8)
    keep = np.zeros_like(piel)
    for i in range(1, n2):
        if st2[i, cv2.CC_STAT_AREA] > 1500:
            keep[lab2 == i] = 1
    front = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 1.5)

if a.poly:
    # contorno manual de los dedos que van DELANTE del paquete (medido con cuadricula.py); sustituye a la deteccion
    pm = np.zeros((H, W), np.uint8)
    for s in a.poly:
        pts = np.array([[int(v) for v in p.split(",")] for p in s.split()], np.int32)
        cv2.fillPoly(pm, [pts], 1)
    front = cv2.GaussianBlur(pm.astype(np.float32), (0, 0), 1.3)

# color y brillo: igualar media y (parcialmente) contraste del paquete que habia (zona de la silueta)
m_old = (cv2.erode((alpha > 0.9).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0)
wr = warp.astype(np.float32)
for c in range(3):
    mo, so = base[..., c][m_old].mean(), base[..., c][m_old].std()
    mw, sw_ = wr[..., c][m_old].mean(), wr[..., c][m_old].std()
    wr[..., c] = (wr[..., c] - mw) * (0.8 + 0.2 * so / max(sw_, 1e-6)) + mo * 1.06
# enfoque de la escena
if a.blur > 0:
    wr = cv2.GaussianBlur(wr, (0, 0), a.blur)
# luz lateral y oclusion en el borde
mpack = alpha
yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32)
xs = dstq[:, 0]
ys = dstq[:, 1]
if a.luz == "izq":
    g = np.clip(1 - (xx_ - xs.min()) / max(xs.max() - xs.min(), 1), 0, 1)
elif a.luz == "der":
    g = np.clip((xx_ - xs.min()) / max(xs.max() - xs.min(), 1), 0, 1)
else:
    g = np.clip(1 - (yy_ - ys.min()) / max(ys.max() - ys.min(), 1), 0, 1)
wr = wr * (0.92 + 0.14 * g)[..., None]
inner = cv2.GaussianBlur(cv2.erode((mpack > 0.5).astype(np.uint8), np.ones((15, 15), np.uint8)).astype(np.float32), (0, 0), 7)
edge = np.clip(mpack - inner, 0, 1)
wr = wr * (1 - 0.22 * edge)[..., None]
# grano de escena
gr = cv2.GaussianBlur(rng.normal(0, a.grano, (H, W)).astype(np.float32), (0, 0), 0.7)
gr = gr * (a.grano / max(gr.std(), 1e-6))
wr = wr + gr[..., None]

# sombra de contacto sobre lo que hay detras (camisa, mano)
dx = 16 if a.luz == "izq" else -16
sombra = cv2.warpAffine(mpack, np.float32([[1, 0, dx], [0, 1, 20]]), (W, H))
sombra = cv2.GaussianBlur(sombra, (0, 0), 16) * (1 - mpack)
res = base.astype(np.float32) * (1 - 0.40 * sombra)[..., None]
# componer: paquete nuevo y, por delante, los dedos del original
pk = np.clip(wr, 0, 255)
res = res * (1 - mpack[..., None]) + pk * mpack[..., None]
fr = front[..., None]
res = res * (1 - fr) + base.astype(np.float32) * fr
Image.fromarray(np.clip(res, 0, 255).astype(np.uint8)).save(a.out)
print("guardado", a.out, "| escala previa", round(esc, 2), "| px de mano delante", int((front > 0.5).sum()))
if a.debug:
    d = pathlib.Path(a.debug)
    d.mkdir(parents=True, exist_ok=True)
    Image.fromarray((alpha * 255).astype(np.uint8)).save(d / "dbg_alpha.png")
    Image.fromarray((front * 255).astype(np.uint8)).save(d / "dbg_mano.png")
    Image.fromarray((sil * 255).astype(np.uint8)).save(d / "dbg_silueta_packshot.png")
