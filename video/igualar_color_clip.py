"""Iguala el color de un clip al ultimo fotograma del clip anterior (corte invisible), sin pasar por Premiere.

Ajusta un polinomio de grado 3 en LAB entre el primer fotograma del clip y el fotograma de referencia (el clip se genero
a partir de ese fotograma, asi que es la misma escena y pose) y lo aplica a TODOS los fotogramas. El audio se copia.
Imprime la diferencia por zonas (pared alta/baja, puerta, toalla, global) antes y despues.

Uso:
  python herramientas/video/igualar_color_clip.py --ref anterior.mp4 --ref-t 5.43 --clip nuevo.mp4 --out nuevo_C.mp4 [--clip-t 0] [--ref-img frame.png]
  (--ref-img sustituye a --ref/--ref-t cuando la referencia ya es un PNG; --clip-t = instante del clip que corresponde a la referencia)
Ejemplo V735: T02 contra T01 crudo, luego el bloque 1 contra el T02 igualado, etc. (la cadena nunca toca el T01).
"""
import argparse, subprocess, sys
import cv2, numpy as np

ZONAS = {"pared_alta": (0.05, 0.26, 0.06, 0.37), "pared_baja": (0.65, 0.77, 0.005, 0.083),
         "puerta": (0.21, 0.47, 0.83, 0.98), "toalla": (0.41, 0.62, 0.0, 0.15)}  # (y0,y1,x0,x1) en fraccion del cuadro


def leer_frame(mp4, t):
    o = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", mp4, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                       capture_output=True).stdout
    return cv2.imdecode(np.frombuffer(o, np.uint8), 1)


def lab(bgr):
    return cv2.cvtColor(bgr.astype(np.float32) / 255.0, cv2.COLOR_BGR2LAB)


GRADO = 3  # grado del polinomio en LAB (3 sigue mejor las sombras: la puerta oscura)


def feats(L):
    from itertools import combinations_with_replacement
    x = L.reshape(-1, 3).astype(np.float64) / np.array([100.0, 50.0, 50.0])
    cols = [np.ones(len(x))]
    for g in range(1, GRADO + 1):
        for c in combinations_with_replacement(range(3), g): cols.append(np.prod(x[:, c], axis=1))
    return np.stack(cols, 1)


def ajustar(src_bgr, dst_bgr):
    s = cv2.resize(src_bgr, (180, 320), interpolation=cv2.INTER_AREA); d = cv2.resize(dst_bgr, (180, 320), interpolation=cv2.INTER_AREA)
    X = feats(lab(s)); Y = lab(d).reshape(-1, 3).astype(np.float64)
    w = np.where(lab(d).reshape(-1, 3)[:, 0] < 30, 6.0, 1.0)[:, None]  # las sombras pesan mas: la puerta oscura no debe subir
    return np.linalg.lstsq(X * w, Y * w, rcond=None)[0]


def aplicar(W, bgr):
    L = lab(bgr); M = (feats(L) @ W).reshape(L.shape).astype(np.float32); M[..., 0] = np.clip(M[..., 0], 0, 100)
    return (np.clip(cv2.cvtColor(M, cv2.COLOR_LAB2BGR), 0, 1) * 255).round().astype(np.uint8)


def zonas(im):
    h, w = im.shape[:2]; L = lab(im); out = {k: L[int(a * h):int(b * h), int(c * w):int(d * w)].reshape(-1, 3).mean(0) for k, (a, b, c, d) in ZONAS.items()}
    out["global"] = L.reshape(-1, 3).mean(0); return out


def informe(titulo, ref, im):
    zr, zi = zonas(ref), zonas(im); tot = 0
    print(titulo)
    for k in zr:
        d = zi[k] - zr[k]; tot += np.abs(d).sum() if k != "global" else 0
        print(f"  {k:11s} ref L {zr[k][0]:5.1f} a {zr[k][1]:5.1f} b {zr[k][2]:5.1f} | clip dif L {d[0]:+5.1f} a {d[1]:+5.1f} b {d[2]:+5.1f}")
    print(f"  DIF TOTAL zonas: {tot:.1f}")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--ref"); ap.add_argument("--ref-t", type=float, default=0); ap.add_argument("--ref-img")
    ap.add_argument("--clip", required=True); ap.add_argument("--out", required=True); ap.add_argument("--clip-t", type=float, default=0); a = ap.parse_args()
    ref = cv2.imread(a.ref_img) if a.ref_img else leer_frame(a.ref, a.ref_t)
    f0 = leer_frame(a.clip, a.clip_t)
    if f0.shape != ref.shape: ref = cv2.resize(ref, (f0.shape[1], f0.shape[0]), interpolation=cv2.INTER_AREA)
    informe("ANTES (primer fotograma del clip contra la referencia):", ref, f0)
    W = ajustar(f0, ref); informe("DESPUES:", ref, aplicar(W, f0))
    cap = cv2.VideoCapture(a.clip); fps = cap.get(cv2.CAP_PROP_FPS); w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-i", a.clip,
                          "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "10", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", a.out],
                         stdin=subprocess.PIPE)
    n = 0
    while True:
        ok, im = cap.read()
        if not ok: break
        p.stdin.write(aplicar(W, im).tobytes()); n += 1
    p.stdin.close(); p.wait(); print("ok", a.out, n, "fotogramas")


if __name__ == "__main__":
    main()
