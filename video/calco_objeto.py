"""Calco de un objeto sobre un plano de vídeo: sustituye un objeto (p. ej. el paquete viejo) por una versión editada UNA sola vez,
siguiendo su movimiento fotograma a fotograma. Todo lo demás del original (cámara, manos, fondo, fundidos) queda intacto.

Por qué: generar/editar cada fotograma por separado (Nano Banana, Omni) parpadea (tamaño y texto cambian de uno a otro).
Aquí el objeto nuevo sale de UNA imagen aprobada y se pega con la homografía del objeto original, con las manos del original delante.

Uso (desde la raíz del repo):
  python herramientas/video/calco_objeto.py CARPETA_FRAMES FOTO_CLAVE_IDX CLAVE_EDITADA.png "x1,y1;x2,y2;x3,y3;x4,y4" SALIDA_DIR [--dilatar 6]
  CARPETA_FRAMES: f0000.png ... (originales, todos del mismo plano); FOTO_CLAVE_IDX: índice del fotograma clave;
  CLAVE_EDITADA: el fotograma clave con el objeto nuevo (cualquier resolución: se alinea con el original por SIFT);
  el polígono son las esquinas del objeto VIEJO en el fotograma clave (sentido horario).
Salida: SALIDA_DIR/c0000.png ... y SALIDA_DIR/mask_*.png (máscara usada) para revisar.
"""
import argparse, glob, os, sys
import cv2, numpy as np


def sift_h(a, b, mask_a=None, ratio=0.75, min_m=12):
    s = cv2.SIFT_create(4000)
    ga = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY); gb = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    ka, da = s.detectAndCompute(ga, mask_a); kb, db = s.detectAndCompute(gb, None)
    if da is None or db is None or len(ka) < 8 or len(kb) < 8:
        return None, 0
    m = cv2.BFMatcher().knnMatch(da, db, k=2)
    good = [x[0] for x in m if len(x) == 2 and x[0].distance < ratio * x[1].distance]
    if len(good) < min_m:
        return None, len(good)
    pa = np.float32([ka[g.queryIdx].pt for g in good]); pb = np.float32([kb[g.trainIdx].pt for g in good])
    H, inl = cv2.findHomography(pa, pb, cv2.RANSAC, 3.0)
    return H, int(inl.sum()) if inl is not None else 0


def hand_mask(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    m = ((hsv[..., 1] < 70) & (hsv[..., 2] > 120)).astype(np.uint8) * 255   # piel pálida gris-verdosa
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return cv2.dilate(m, np.ones((9, 9), np.uint8))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("frames"); ap.add_argument("key", type=int); ap.add_argument("edited"); ap.add_argument("quad"); ap.add_argument("out")
    ap.add_argument("--dilatar", type=int, default=6)
    a = ap.parse_args()
    fs = sorted(glob.glob(os.path.join(a.frames, "f*.png"))); os.makedirs(a.out, exist_ok=True)
    imgs = [cv2.imread(f) for f in fs]; h, w = imgs[0].shape[:2]
    quad = np.float32([[float(v) for v in p.split(",")] for p in a.quad.split(";")])
    k = a.key
    ed = cv2.imread(a.edited); ed = cv2.resize(ed, (w, h), interpolation=cv2.INTER_LANCZOS4)
    Ha, n = sift_h(ed, imgs[k])                      # alinea la clave editada con el original
    print("alineacion editada->original, inliers", n)
    ed_al = cv2.warpPerspective(ed, Ha, (w, h), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    poly = np.zeros((h, w), np.uint8); cv2.fillConvexPoly(poly, quad.astype(np.int32), 255)
    poly = cv2.dilate(poly, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * a.dilatar + 1,) * 2))
    # homografias clave -> t, encadenadas desde la clave hacia ambos lados
    Hk = {k: np.eye(3)}
    for direction in (1, -1):
        cur = np.eye(3); t = k
        while 0 <= t + direction < len(imgs):
            n_ = t + direction
            mk = cv2.warpPerspective(poly, cur, (w, h)) if direction else poly   # zona del objeto en el fotograma t
            H, inl = sift_h(imgs[t], imgs[n_], mk)
            if H is None:
                H = np.eye(3); print("  sin homografia", t, "->", n_, "(se mantiene la anterior)")
            cur = H @ cur; Hk[n_] = cur.copy(); t = n_
    # refinado directo contra el fotograma clave (ECC): la cadena de homografias acumula deriva cuando el objeto cambia de postura
    tmpl = cv2.GaussianBlur(cv2.cvtColor(imgs[k], cv2.COLOR_BGR2GRAY), (0, 0), 1.0).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6)
    for t in range(len(imgs)):
        if t == k:
            continue
        inp = cv2.GaussianBlur(cv2.cvtColor(imgs[t], cv2.COLOR_BGR2GRAY), (0, 0), 1.0).astype(np.float32)
        mk = cv2.erode(cv2.warpPerspective(poly, Hk[t], (w, h)), np.ones((15, 15), np.uint8))
        mk = cv2.bitwise_and(mk, cv2.bitwise_not(hand_mask(imgs[t])))
        Wm = (Hk[t] / Hk[t][2, 2]).astype(np.float32)
        try:
            cc, Wm = cv2.findTransformECC(tmpl, inp, Wm, cv2.MOTION_HOMOGRAPHY, crit, mk, 5)
            if cc > 0.5:
                Hk[t] = Wm.astype(np.float64)
            else:
                print("  ECC baja correlacion", t, round(cc, 2), "(se mantiene la cadena)")
        except cv2.error:
            print("  ECC no converge", t, "(se mantiene la cadena)")
    bad = 0
    for t in range(len(imgs)):
        H = Hk[t]
        new = cv2.warpPerspective(ed_al, H, (w, h), flags=cv2.INTER_LANCZOS4)
        m = cv2.warpPerspective(poly, H, (w, h)).astype(np.float32)
        m = cv2.GaussianBlur(m, (0, 0), 1.5) / 255.0
        hm = hand_mask(imgs[t]).astype(np.float32) / 255.0
        hm = cv2.GaussianBlur(hm, (0, 0), 1.0)
        alpha = (m * (1 - hm))[..., None]
        outf = (imgs[t].astype(np.float32) * (1 - alpha) + new.astype(np.float32) * alpha).astype(np.uint8)
        cv2.imwrite(os.path.join(a.out, f"c{t:04d}.png"), outf)
        if t % 10 == 0:
            cv2.imwrite(os.path.join(a.out, f"mask_{t:04d}.png"), (alpha[..., 0] * 255).astype(np.uint8))
    print("listo", len(imgs), "fotogramas")


if __name__ == "__main__":
    sys.exit(main())
