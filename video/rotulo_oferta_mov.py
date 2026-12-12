r"""Rotulo de oferta de dos lineas con el estilo del original de V775 (medido en REF/V775_Reference.mp4, seg. 167,3-170,4, y pasado a 1080x1920):
amarillo (238,247,16), Montserrat ExtraBold en mayusculas, sombra negra suave, sin caja, arriba sobre el techo (linea 1 al 16 % de la altura, linea 2 al 21 %).
Animacion copiada del original: la linea 1 entra en ~0,35 s subiendo y ampliandose (escala 0,7->1, 55 px, opacidad 0->1) y se queda fija; la linea 2 se funde en 0,5 s
y va creciendo mientras se mantiene (escala 1-0,49*(1-p)^2 con p = tiempo/2 s, tope 1). Ambas desaparecen en seco en --fin (el corte del plano).
Salida: .mov ProRes 4444 con alfa de toda la secuencia (--dur), para soltarlo en el segundo 0 sobre la pista de arriba, como los subtitulos.
uso: python herramientas/video/rotulo_oferta_mov.py --linea1 "COMPRA 2" --linea2 "LLEVATE 1 GRATIS" --t1 158.47 --t2 159.87 --fin 161.875 --dur 181.5833 --fps 24 --salida <x.mov>
(--png t x.png saca el fotograma de ese instante para comparar). Si otro original usa otro estilo, hay que medirlo de nuevo. Coste: solo CPU, 0 $."""
import sys as _s, pathlib as _pl
_s.path.insert(0, str(_pl.Path(__file__).resolve().parents[1] / '_comun'))
from salida_segura import libre as _libre
import argparse, pathlib, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--linea1", required=True); ap.add_argument("--linea2", required=True)
ap.add_argument("--t1", type=float, required=True); ap.add_argument("--t2", type=float, required=True); ap.add_argument("--fin", type=float, required=True)
ap.add_argument("--dur", type=float, required=True); ap.add_argument("--fps", type=int, default=24)
ap.add_argument("--salida"); ap.add_argument("--png", nargs=2, metavar=("T", "ARCHIVO"))
ap.add_argument("--ancho", type=int, default=1080); ap.add_argument("--alto", type=int, default=1920)
ap.add_argument("--fuente", default="C:/Windows/Fonts/Montserrat-ExtraBold.ttf")
a = ap.parse_args()
COL = (238, 247, 16)
K = a.ancho / 720.0
# alturas de mayuscula medidas en 720x1280: linea 1 = 24 px, linea 2 = 22 px; centros y = 205,5 y 271
def tam(capalto):
    f100 = ImageFont.truetype(a.fuente, 100); bb = f100.getbbox("H")
    return capalto / ((bb[3] - bb[1]) / 100.0)
F1 = ImageFont.truetype(a.fuente, round(tam(24 * K)))
F2 = ImageFont.truetype(a.fuente, round(tam(22 * K)))
Y1, Y2 = 205.5 * K, 271.0 * K
ease = lambda p: 1 - (1 - min(max(p, 0), 1)) ** 3


def linea(texto, F, cy, escala, dy, alfa):
    im = Image.new("RGBA", (a.ancho, a.alto), (0, 0, 0, 0))
    if alfa <= 0.004:
        return im
    d = ImageDraw.Draw(im)
    bb = d.textbbox((0, 0), texto, font=F, anchor="ls")
    w, h = bb[2] - bb[0], F.getbbox("H")[3] - F.getbbox("H")[1]
    lay = Image.new("RGBA", (int(w + 60), int(h * 2 + 60)), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ox, base = 30 - bb[0], 30 + h * 1.2
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((ox, base + 4), texto, font=F, fill=(0, 0, 0, 150), anchor="ls")
    sh = sh.filter(ImageFilter.GaussianBlur(3))
    lay = Image.alpha_composite(lay, sh); ImageDraw.Draw(lay).text((ox, base), texto, font=F, fill=COL + (255,), anchor="ls")
    s = max(escala, 0.05); lay = lay.resize((max(1, round(lay.width * s)), max(1, round(lay.height * s))), Image.LANCZOS)
    if alfa < 0.999:
        r, g, b, al = lay.split(); lay = Image.merge("RGBA", (r, g, b, al.point(lambda v: int(v * alfa))))
    cx = a.ancho / 2; cap_centro = base - h / 2     # centro de las mayusculas dentro del lienzo
    im.alpha_composite(lay, (round(cx - lay.width / 2), round(cy + dy - cap_centro * s)))
    return im


def fotograma(t):
    im = Image.new("RGBA", (a.ancho, a.alto), (0, 0, 0, 0))
    if t < a.fin:
        p = (t - a.t1) / 0.35; e = ease(p)
        if t >= a.t1:
            im.alpha_composite(linea(a.linea1, F1, Y1, 0.7 + 0.3 * e, 55 * (a.ancho / 1080) * (1 - e), min(1.0, p * 2.2)))
        if t >= a.t2:
            q = (t - a.t2) / 2.0
            im.alpha_composite(linea(a.linea2, F2, Y2, 1 - 0.49 * (1 - min(q, 1)) ** 2, 0, min(1.0, (t - a.t2) / 0.5)))
    return im


if a.png:
    fotograma(float(a.png[0])).save(a.png[1]); print("PNG ->", a.png[1]); raise SystemExit(0)
if not a.salida:
    raise SystemExit("falta --salida")
fr = 1.0 / a.fps; nf = lambda s: round(s * a.fps); total = nf(a.dur)
tmp = pathlib.Path(tempfile.mkdtemp(prefix="rotulo_")); vacio = tmp / "vacio.png"
Image.new("RGBA", (a.ancho, a.alto), (0, 0, 0, 0)).save(vacio)
k0, k1 = nf(a.t1), nf(a.fin)
lista = []
if k0 > 0: lista.append((vacio, k0 * fr))
for k in range(k0, k1):
    p = tmp / f"r{k:05d}.png"; fotograma(k * fr).save(p); lista.append((p, fr))
if total > k1: lista.append((vacio, (total - k1) * fr))
lista[0] = (lista[0][0], lista[0][1] + 0.02); lista[-1] = (lista[-1][0], max(lista[-1][1] - 0.02, fr))
with open(tmp / "lista.txt", "w", encoding="utf-8") as f:
    for p, d in lista: f.write(f"file '{p.as_posix()}'\nduration {d:.6f}\n")
    f.write(f"file '{lista[-1][0].as_posix()}'\n")
sal = _libre(a.salida); sal.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "lista.txt"), "-r", str(a.fps), "-vf", "format=yuva444p10le",
                "-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le", "-vendor", "apl0", "-frames:v", str(total), str(sal)], check=True)
print(f"{k1 - k0} fotogramas animados -> {sal} ({sal.stat().st_size / 1e6:.1f} MB, {total} fotogramas)")
