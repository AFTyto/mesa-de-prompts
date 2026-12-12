r"""Sustituye el paquete de un clip de camara FIJA por el paquete corregido, fotograma a fotograma, sin volver a generar el clip.

Cuando el clip ya esta aprobado y solo falla el paquete (texto viejo, falta la franja superior o la insignia 18 EN 1), se compone
el packshot real sobre UN fotograma (herramientas/imagen/componer_paquete.py) y este script pega ese resultado en todos los
fotogramas. Donde algo pasa por encima del paquete (burbujas, rotulos, dedos) el fotograma se respeta.

Uso:
    python <repo>\herramientas\video\paquete_parche_clip.py --entrada clip.mp4 --ref-vieja f3.png --ref-nueva f3_new.png \
        --salida clip_v2.mp4 [--silueta sil.png] [--umbral 34] [--margen 3] [--crf 14] [--debug DIR]

--ref-vieja : el fotograma del clip (PNG a la resolucion del clip) usado como base en componer_paquete.py.
--ref-nueva : ese mismo fotograma con el paquete corregido.
--umbral    : diferencia (0-255) respecto a --ref-vieja a partir de la cual se considera que algo tapa el paquete y se conserva el original.
La salida lleva el mismo codec y formato que el original (sin etiquetas de color, igual que los clips de V727).
No sobrescribe: si --salida existe, aborta (regla: cada version con nombre nuevo).
"""
import argparse
import pathlib
import subprocess
import sys

import cv2
import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--entrada", required=True)
    ap.add_argument("--ref-vieja", required=True)
    ap.add_argument("--ref-nueva", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--silueta", help="PNG (blanco = paquete) con la silueta del paquete VIEJO en la referencia; el parche solo se pega dentro de ella, "
                    "asi se conservan las esquinas redondeadas y el apoyo en el pedestal del original")
    ap.add_argument("--seguir", action="store_true", help="el paquete se mueve: seguirlo fotograma a fotograma (ECC afin)")
    ap.add_argument("--oclusion", choices=["diff", "hueso"], default="diff",
                    help="como detectar lo que tapa el paquete: diff = cambio respecto a --ref-vieja (clips fijos); hueso = objetos claros y poco saturados "
                         "(dedos, huesos), para clips generados donde el texto viejo del paquete cambia de un fotograma a otro")
    ap.add_argument("--integrar", type=float, default=0.0,
                    help="sigma (px) con la que el parche hereda la luz y el color de baja frecuencia del paquete viejo (0 = no); evita el efecto pegatina. 25-40 suele ir bien")
    ap.add_argument("--umbral", type=float, default=34.0)
    ap.add_argument("--margen", type=int, default=3)
    ap.add_argument("--crf", type=int, default=14)
    ap.add_argument("--debug")
    a = ap.parse_args()
    if pathlib.Path(a.salida).exists():
        sys.exit("la salida ya existe; usa otro nombre: " + a.salida)

    old = cv2.imread(a.ref_vieja)
    new = cv2.imread(a.ref_nueva)
    H, W = old.shape[:2]
    cap = cv2.VideoCapture(a.entrada)
    fps = cap.get(5) or 25
    if (int(cap.get(3)), int(cap.get(4))) != (W, H):
        sys.exit("el clip y las referencias no tienen la misma resolucion")
    cap.release()

    # zona del paquete = donde la referencia nueva difiere de la vieja (paquete entero) + margen
    d0 = np.abs(new.astype(np.int16) - old.astype(np.int16)).max(axis=2)
    zona = (d0 > 10).astype(np.uint8)
    zona = cv2.morphologyEx(zona, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(zona)
    zona = (lab == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)
    cnts, _ = cv2.findContours(zona, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    zona = np.zeros_like(zona)
    cv2.drawContours(zona, cnts, -1, 1, -1)  # relleno sin huecos
    if a.silueta:
        sil = (cv2.imread(a.silueta, cv2.IMREAD_GRAYSCALE) > 127).astype(np.uint8)
        zona = zona & sil
    else:
        zona = cv2.dilate(zona, np.ones((2 * a.margen + 1, 2 * a.margen + 1), np.uint8))
    base_mask = cv2.GaussianBlur(zona.astype(np.float32), (0, 0), 1.2)[..., None]

    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.entrada, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf),
                            "-pix_fmt", "yuv420p", "-an", a.salida], stdin=subprocess.PIPE)
    new_f = new.astype(np.float32)
    old_f = old.astype(np.float32)
    if a.integrar > 0:
        zf = zona.astype(np.float32)
        den = cv2.GaussianBlur(zf, (0, 0), a.integrar) + 1e-4
        lo_old = cv2.GaussianBlur(old_f * zf[..., None], (0, 0), a.integrar) / den[..., None]
        lo_new = cv2.GaussianBlur(new_f * zf[..., None], (0, 0), a.integrar) / den[..., None]
        ganancia = np.clip(lo_old / np.maximum(lo_new, 1.0), 0.6, 1.5)
        new_f = np.clip(new_f * ganancia, 0, 255)
    k, tapado, fallos = 0, [], 0
    dbg = pathlib.Path(a.debug) if a.debug else None
    if dbg:
        dbg.mkdir(parents=True, exist_ok=True)
    # --seguir: el paquete se mueve (va en una mano, hay vibracion): se sigue con ECC afin (a media escala) dentro de la silueta
    warp = np.eye(2, 3, dtype=np.float32)
    if a.seguir:
        gh = cv2.resize(cv2.cvtColor(cv2.GaussianBlur(old, (0, 0), 1.0), cv2.COLOR_BGR2GRAY), (W // 2, H // 2)).astype(np.float32)
        mh = cv2.resize(cv2.erode(zona, np.ones((15, 15), np.uint8)), (W // 2, H // 2), interpolation=cv2.INTER_NEAREST)
        crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 120, 1e-5)
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        if a.seguir:
            gf = cv2.resize(cv2.cvtColor(cv2.GaussianBlur(fr, (0, 0), 1.0), cv2.COLOR_BGR2GRAY), (W // 2, H // 2)).astype(np.float32)
            w2 = warp.copy()
            w2[:, 2] /= 2.0
            try:
                cc, w2 = cv2.findTransformECC(gh, gf, w2, cv2.MOTION_AFFINE, crit, mh, 5)
                if cc > 0.5:
                    warp = w2.copy()
                    warp[:, 2] *= 2.0
                else:
                    fallos += 1
            except cv2.error:
                fallos += 1
        if a.seguir:
            new_w = cv2.warpAffine(new_f, warp, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            old_w = cv2.warpAffine(old_f, warp, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            base_w = cv2.warpAffine(base_mask[..., 0], warp, (W, H), flags=cv2.INTER_LINEAR)[..., None]
            zona_w = base_w[..., 0] > 0.5
        else:
            new_w, old_w, base_w, zona_w = new_f, old_f, base_mask, zona.astype(bool)
        if a.oclusion == "hueso":
            fb = cv2.GaussianBlur(fr, (0, 0), 2.0)
            hs = cv2.cvtColor(fb, cv2.COLOR_BGR2HSV)
            gg = cv2.cvtColor(fb, cv2.COLOR_BGR2GRAY)
            cubre = ((gg > 150) & (hs[..., 1] < 115)).astype(np.uint8)
        else:
            diff = np.abs(fr.astype(np.float32) - old_w).max(axis=2)
            diff = cv2.GaussianBlur(diff, (0, 0), 2.0)
            cubre = (diff > a.umbral).astype(np.uint8)
        cubre = cv2.dilate(cubre, np.ones((7, 7), np.uint8))
        cubre = cv2.GaussianBlur(cubre.astype(np.float32), (0, 0), 1.5)[..., None]
        m = base_w * (1.0 - cubre)
        # el paquete cambia de brillo con la luz del clip: se aplica la razon media fuera del texto, limitada
        reg = zona_w & (cubre[..., 0] < 0.05)
        if reg.any():
            r = float(np.clip(fr[reg].mean() / max(old_w[reg].mean(), 1.0), 0.85, 1.15))
        else:
            r = 1.0
        parche = np.clip(new_w * r, 0, 255)
        out = np.clip(fr.astype(np.float32) * (1 - m) + parche * m, 0, 255).astype(np.uint8)
        tapado.append(float(((cubre[..., 0] > 0.5) & zona_w).sum()) / max(int(zona_w.sum()), 1))
        if dbg and k % 25 == 0:
            cv2.imwrite(str(dbg / f"f{k:03d}.png"), out)
        enc.stdin.write(out.tobytes())
        k += 1
    enc.stdin.close()
    enc.wait()
    dec.wait()
    print(f"ok {a.salida} | {k} fotogramas | tapado medio {np.mean(tapado):.3f} | maximo {np.max(tapado):.3f}"
          + (f" | seguimiento fallido en {fallos}" if a.seguir else ""))


if __name__ == "__main__":
    main()
