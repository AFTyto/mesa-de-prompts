"""Nucleo del igualado de color. Todo el ajuste de una escena y de cada plano es una FUNCION DE COLOR (Lab -> Lab), asi que se puede
hornear en una LUT 3D (.cube) y aplicar igual a una imagen, a un clip de video con ffmpeg (lut3d) o en Premiere (Lumetri, Look/LUT).

Piezas:
  peso_piel(lab)            pertenencia suave a "piel" segun color (tono, croma, luminosidad); sirve para no cambiar el tono de piel
  ajustar_escena(gens, refs) ajusta el color de las imagenes generadas de una escena al de sus fotogramas de referencia
                             modo "curvas" (por canal) o "transporte" (transferencia de distribucion 3D, copia mejor la paleta)
  residuo(f, gen, ref)       desplazamiento por plano hacia SU fotograma de referencia (luminosidad y color medio sin piel)
  lut_desde(f, d, K)         LUT 33x33x33 de la funcion escena + residuo
  aplicar_lut(rgb, lut)      aplica la LUT a una imagen (interpolacion trilineal)
  exportar_cube(lut, ruta)   escribe el .cube
"""
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter1d
from skimage import color

RANGOS = [(0, 100), (-60, 60), (-60, 60)]
N_LUT = 33


def trap(x, a, b, c, d):
    return np.clip(np.minimum((x - a) / max(b - a, 1e-6), (d - x) / max(d - c, 1e-6)), 0, 1)


def peso_piel(lab):
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    C = np.hypot(a, b)
    h = np.degrees(np.arctan2(b, a)) % 360
    return (trap(h, 8, 18, 72, 85) * trap(C, 5, 10, 50, 62) * trap(L, 14, 24, 85, 93)).astype(np.float32)


def pequena(rgb, w=384):
    im = Image.fromarray((rgb * 255 + 0.5).astype(np.uint8))
    return np.asarray(im.resize((w, max(1, int(w * im.height / im.width))), Image.LANCZOS)).astype(np.float32) / 255.0


def _pool(rgbs, n=60000):
    cols = []
    for r in rgbs:
        lab = color.rgb2lab(pequena(r)).reshape(-1, 3)
        cols.append(lab[:: max(1, len(lab) // n)])
    return np.concatenate(cols)


def _curvas(src, tgt, max_croma):
    cv = []
    qs = np.linspace(0.0005, 0.9995, 2000)
    for c, (lo, hi) in enumerate(RANGOS):
        x = np.linspace(lo, hi, 1024)
        sq, tq = np.quantile(src[:, c], qs), np.quantile(tgt[:, c], qs)
        y = np.interp(x, sq, tq)
        y[x < sq[0]] = x[x < sq[0]] + (tq[0] - sq[0])
        y[x > sq[-1]] = x[x > sq[-1]] + (tq[-1] - sq[-1])
        y = np.maximum.accumulate(gaussian_filter1d(y, 6))
        if c > 0:
            y = x + np.clip(y - x, -max_croma, max_croma)
        cv.append(y)
    return cv


def _idt(src, tgt, iters, seed=3):
    rng = np.random.default_rng(seed)
    cur = src.copy()
    etapas = []
    qs = np.linspace(0.001, 0.999, 256)
    for _ in range(iters):
        Rm, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        zs, zt = cur @ Rm.T, tgt @ Rm.T
        sq = [np.quantile(zs[:, c], qs) for c in range(3)]
        tq = [np.quantile(zt[:, c], qs) for c in range(3)]
        for c in range(3):
            zs[:, c] = np.interp(zs[:, c], sq[c], tq[c])
        cur = zs @ Rm
        etapas.append((Rm.astype(np.float32), sq, tq))
    return etapas


def ajustar_escena(gens, refs, modo="curvas", piel=0.75, max_croma=10.0, fuerza=1.0, iters=14):
    """gens, refs: listas de imagenes RGB float32 [0,1]. Devuelve f(lab)->lab (funcion de color pura)."""
    src, tgt = _pool(gens), _pool(refs)
    if modo == "curvas":
        cv = _curvas(src, tgt, max_croma)

        def f(lab):
            out = lab.copy()
            sk = peso_piel(lab)
            for c, (lo, hi) in enumerate(RANGOS):
                x = np.linspace(lo, hi, 1024)
                d = np.interp(lab[..., c], x, cv[c]) - lab[..., c]
                if c > 0:
                    d = d * (1.0 - piel * sk)
                out[..., c] = lab[..., c] + d * fuerza
            return out
    else:
        etapas = _idt(src, tgt, iters)

        def f(lab):
            z = lab.reshape(-1, 3).astype(np.float32)
            for Rm, sq, tq in etapas:
                w = z @ Rm.T
                for c in range(3):
                    w[:, c] = np.interp(w[:, c], sq[c], tq[c])
                z = w @ Rm
            d = z.reshape(lab.shape) - lab
            sk = peso_piel(lab)
            d[..., 1:] = np.clip(d[..., 1:], -max_croma, max_croma) * (1.0 - piel * sk)[..., None]
            return lab + d * fuerza
    return f


def medias(lab, umbral_piel=0.5):
    p = peso_piel(lab) > umbral_piel
    nop = ~p if (~p).sum() > 500 else np.ones_like(p)
    return np.array([lab[..., 0].mean(), lab[..., 1][nop].mean(), lab[..., 2][nop].mean()])


def residuo(f, gen, ref):
    """d = color medio de la referencia - color medio de la imagen ya corregida con la curva de escena (L con todo, a/b sin piel)."""
    cur = f(color.rgb2lab(pequena(gen, 256)))
    return medias(color.rgb2lab(pequena(ref, 256))) - medias(cur)


def con_residuo(lab, d, K=1.0, piel=0.75):
    sk = peso_piel(lab)
    w = np.clip(lab[..., 0] / 20, 0, 1) * np.clip((100 - lab[..., 0]) / 20, 0, 1)
    out = lab.copy()
    out[..., 0] += d[0] * K * w
    out[..., 1] += d[1] * K * w * (1 - piel * sk)
    out[..., 2] += d[2] * K * w * (1 - piel * sk)
    return out


def lut_desde(f, d=None, K=1.0, piel=0.75, n=N_LUT):
    x = np.linspace(0, 1, n, dtype=np.float32)
    r, g, b = np.meshgrid(x, x, x, indexing="ij")
    rgb = np.stack([r, g, b], -1).reshape(-1, 3)
    lab = color.rgb2lab(rgb.reshape(-1, 1, 3)).reshape(-1, 3)
    out = f(lab)
    if d is not None:
        out = con_residuo(out, d, K, piel)
    res = np.clip(color.lab2rgb(out.reshape(-1, 1, 3)).reshape(-1, 3), 0, 1).astype(np.float32)
    return res.reshape(n, n, n, 3)  # indices [r, g, b]


def aplicar_lut(rgb, lut):
    n = lut.shape[0]
    h, w, _ = rgb.shape
    co = (np.clip(rgb, 0, 1) * (n - 1)).reshape(-1, 3).T
    out = np.empty((h * w, 3), np.float32)
    for c in range(3):
        out[:, c] = map_coordinates(lut[..., c], co, order=1, mode="nearest")
    return out.reshape(h, w, 3)


def exportar_cube(lut, ruta, titulo="PBB"):
    n = lut.shape[0]
    arr = lut.transpose(2, 1, 0, 3).reshape(-1, 3)  # .cube: el rojo varia mas rapido
    with open(ruta, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f'TITLE "{titulo}"\nLUT_3D_SIZE {n}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n')
        for p in arr:
            fh.write(f"{p[0]:.6f} {p[1]:.6f} {p[2]:.6f}\n")


def quemado(rgb):
    return float((rgb.max(2) >= 0.98).mean())


def rodilla(cur, pre):
    """Si el ajuste quema luces (mas pixeles saturados que la imagen original), comprime las luces. Devuelve (imagen, aplicada)."""
    if quemado(cur) - quemado(pre) < 0.008:
        return cur, False
    Lp = np.percentile(color.rgb2lab(pre[::4, ::4])[..., 0], 99.7)
    lab = color.rgb2lab(cur)
    k = 78.0
    tgt = max(min(Lp, 97.0), k + 4)
    L = lab[..., 0]
    hi = L > k
    L[hi] = k + (L[hi] - k) * (tgt - k) / max(100.0 - k, 1e-3)
    lab[..., 0] = L
    return np.clip(color.lab2rgb(lab), 0, 1).astype(np.float32), True
