r"""Subtitulos en PILDORA con el estilo del original de V775 (medido sobre su referencia y sobre un fotograma 1080x1920): texto blanco Montserrat Bold 60,
minusculas y SIN signos de puntuacion (asi son los del original), sobre una pildora negra al 50 % de transparencia, esquinas redondeadas, una sola linea,
centrada al 71 % de la altura. Medidas en 1080x1920: pildora 97 de alto, relleno lateral 14,6, radio 14, linea de base a 70 px del borde superior de la pildora,
centro de la pildora en y=1365,5. Si una cue no cabe en --maxw se parte en dos lineas (las pildoras se tocan).
Los cues salen de un *_cues.txt ('h:mm:ss.cc -> h:mm:ss.cc  texto', dos espacios) y el .mov es ProRes 4444 con alfa para soltar sobre Premiere.
  python herramientas/video/subs_pildora_mov.py --cues x_cues.txt --salida <carpeta>/V775_ES_subs.mov --dur 181.583 --fps 24 [--nombres Selvia]
  --png x.png --texto "you're up at 3:00am"   (una cue suelta, para comparar con un fotograma)
Si otro original usa otro estilo, hay que medirlo de nuevo. Cambio de cue = salto limpio. Coste: solo CPU, 0 $."""
import sys as _s, pathlib as _pl
_s.path.insert(0, str(_pl.Path(__file__).resolve().parents[1] / '_comun'))
from salida_segura import libre as _libre
import argparse
import pathlib
import re
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--cues", default=None, help="*_cues.txt: 'h:mm:ss.cc -> h:mm:ss.cc  texto' por linea")
ap.add_argument("--salida", default=None)
ap.add_argument("--dur", type=float, default=0)
ap.add_argument("--png", default=None, help="en vez del .mov, un PNG transparente con --texto (una sola cue)")
ap.add_argument("--texto", default=None)
ap.add_argument("--fps", type=int, default=25)
ap.add_argument("--ancho", type=int, default=1080)
ap.add_argument("--alto", type=int, default=1920)
ap.add_argument("--cy", type=float, default=1365.5, help="y del centro de la pildora")
ap.add_argument("--tam", type=int, default=60)
ap.add_argument("--caja-alto", type=int, default=97)
ap.add_argument("--pad", type=float, default=14.6)
ap.add_argument("--radio", type=int, default=14)
ap.add_argument("--maxw", type=int, default=980, help="ancho maximo de caja")
ap.add_argument("--alfa", type=int, default=128, help="opacidad del fondo negro (0-255)")
ap.add_argument("--base", type=int, default=70, help="linea de base a N px del borde superior de la pildora")
ap.add_argument("--nombres", nargs="*", default=[], help="palabras que conservan su mayuscula (marca)")
ap.add_argument("--no-limpiar", action="store_true", help="no pasar a minusculas ni quitar signos")
ap.add_argument("--fuente", default="C:/Windows/Fonts/Montserrat-Bold.ttf")
a = ap.parse_args()


def seg(t):
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def limpiar(t):
    if a.no_limpiar:
        return t
    t = re.sub(r"[.,;:!?\u00bf\u00a1\"()\u2026]", "", t).strip()
    return " ".join(w if w.strip(".,") in a.nombres else w.lower() for w in t.split())


cues = []
if not a.cues and not a.png:
    raise SystemExit("falta --cues (o --png con --texto)")
for ln in (pathlib.Path(a.cues).read_text(encoding="utf-8").splitlines() if a.cues else []):
    m = re.match(r"(\d+:\d\d:\d\d\.\d+)\s*->\s*(\d+:\d\d:\d\d\.\d+)\s{2}(.+)$", ln)
    if m:
        cues.append((seg(m.group(1)), seg(m.group(2)), limpiar(m.group(3).strip())))
if not cues and not a.png:
    raise SystemExit("no hay cues en " + str(a.cues))

F = ImageFont.truetype(a.fuente, a.tam)
asc, desc = F.getmetrics()


def lineas(txt):
    """Una linea si cabe; si no, dos lineas con el reparto que minimiza la mas ancha (sin palabra huerfana)."""
    pal = txt.split()
    if F.getlength(txt) + 2 * a.pad <= a.maxw or len(pal) < 2:
        return [txt]
    mejor = min(range(1, len(pal)), key=lambda k: max(F.getlength(" ".join(pal[:k])), F.getlength(" ".join(pal[k:]))))
    return [" ".join(pal[:mejor]), " ".join(pal[mejor:])]


def imagen(txt):
    im = Image.new("RGBA", (a.ancho, a.alto), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    L = lineas(txt)
    top = a.cy - len(L) * a.caja_alto / 2
    for i, l in enumerate(L):
        w = F.getlength(l) + 2 * a.pad
        x0 = (a.ancho - w) / 2
        y0 = top + i * a.caja_alto
        d.rounded_rectangle((x0, y0, x0 + w, y0 + a.caja_alto), radius=a.radio, fill=(0, 0, 0, a.alfa))
        d.text((x0 + a.pad, y0 + a.base), l, font=F, fill=(255, 255, 255, 255), anchor="ls")
    return im


if a.png:
    pathlib.Path(a.png).parent.mkdir(parents=True, exist_ok=True)
    imagen(limpiar(a.texto)).save(a.png)
    print("PNG ->", a.png)
    raise SystemExit(0)
tmp = pathlib.Path(tempfile.mkdtemp(prefix="cajas_"))
vacio = tmp / "vacio.png"
Image.new("RGBA", (a.ancho, a.alto), (0, 0, 0, 0)).save(vacio)
fr = 1.0 / a.fps
lista = []
t = 0.0
nf = lambda s: round(s * a.fps)
pos = 0
for i, (s, e, txt) in enumerate(cues):
    fi, ff = nf(s), nf(e)
    if fi > pos:
        lista.append((vacio, (fi - pos) * fr))
    p = tmp / f"c{i:03d}.png"
    imagen(txt).save(p)
    lista.append((p, (ff - fi) * fr))
    pos = ff
total = nf(a.dur)
if total > pos:
    lista.append((vacio, (total - pos) * fr))
# ffmpeg redondea los pts hacia abajo: se desplazan 10 ms para que cada cambio caiga EN su fotograma y no uno antes
lista[0] = (lista[0][0], lista[0][1] + 0.02)
lista[-1] = (lista[-1][0], max(lista[-1][1] - 0.02, fr))
txtc = tmp / "lista.txt"
with open(txtc, "w", encoding="utf-8") as f:
    for p, d in lista:
        f.write(f"file '{p.as_posix()}'\nduration {d:.6f}\n")
    f.write(f"file '{lista[-1][0].as_posix()}'\n")
if not a.salida:
    raise SystemExit("falta --salida")
salida = _libre(a.salida)
salida.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(txtc), "-r", str(a.fps), "-vf", "format=yuva444p10le",
                "-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le", "-vendor", "apl0", "-frames:v", str(total), str(salida)], check=True)
print(f"{len(cues)} cues -> {salida} ({salida.stat().st_size/1e6:.1f} MB, {total} fotogramas)")
