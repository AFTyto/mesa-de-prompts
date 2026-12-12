r"""Subtitulos con el estilo del ORIGINAL de V786 (medido sobre REF/V786_Reference.mp4, 720x1280): texto blanco Bold sobre una caja gris oscura
translucida por linea (las cajas de dos lineas se tocan), una caja por linea con el ancho de su texto, centradas; centro del bloque al 77 % de la altura
(y 987 sobre 1280). Medidas en 720x1280: caja de una linea 62 px de alto (y 925-987 la primera), relleno lateral 27, radio 10, letra Open Sans Bold 39 (el original lleva una
Inter parecida; con esta el texto de "chorrito debil goteadas" mide 455 px frente a los 460 del original). Todo se escala si --ancho/--alto no son 720x1280.
Entrada: un *_cues.txt de subs_karaoke_mov.py ('h:mm:ss.cc -> h:mm:ss.cc  texto'). Salida: .mov ProRes 4444 con alfa para soltar sobre la secuencia.
  python herramientas/video/subs_original_caja_gris_mov.py --cues x_cues.txt --salida <x>.mov --dur 180.27 --fps 30 --ancho 1080 --alto 1920
Cambio de cue = salto limpio. Coste: solo CPU, 0 $. Si otro original usa otro estilo, hay que medirlo de nuevo (ver subs_cajas_mov.py para cajas blancas)."""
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
ap.add_argument("--roja", action="store_true", help="con --png: caja roja con letra blanca")
ap.add_argument("--fps", type=int, default=25)
ap.add_argument("--ancho", type=int, default=1080)
ap.add_argument("--alto", type=int, default=1920)
ap.add_argument("--cy", type=int, default=0, help="y del centro del bloque (0 = 77 %% de la altura)")
ap.add_argument("--tam", type=int, default=0)
ap.add_argument("--caja-alto", type=int, default=0)
ap.add_argument("--pad", type=int, default=0)
ap.add_argument("--radio", type=int, default=0)
ap.add_argument("--maxw", type=int, default=0, help="ancho maximo de caja (0 = calibrado)")
ap.add_argument("--rojas", type=int, default=0, help="cuantas cues iniciales van en caja roja con texto blanco (el hook)")
ap.add_argument("--rojo", default="8A0000")
ap.add_argument("--fuente", default="C:/Windows/Fonts/OpenSans-Bold.ttf")
a = ap.parse_args()
K = a.ancho / 720.0
a.tam = a.tam or round(39 * K)
a.caja_alto = a.caja_alto or round(62 * K)
a.pad = a.pad or round(27 * K)
a.radio = a.radio or round(10 * K)
a.maxw = a.maxw or round(560 * K)
a.cy = a.cy or round(987 * K)
FONDO = (18, 18, 20, 178)   # gris muy oscuro, ~70 % opaco (medido a ojo sobre el original)


def seg(t):
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


cues = []
if not a.cues and not a.png:
    raise SystemExit("falta --cues (o --png con --texto)")
for ln in (pathlib.Path(a.cues).read_text(encoding="utf-8").splitlines() if a.cues else []):
    m = re.match(r"(\d+:\d\d:\d\d\.\d+)\s*->\s*(\d+:\d\d:\d\d\.\d+)\s{2}(.+)$", ln)
    if m:
        cues.append((seg(m.group(1)), seg(m.group(2)), m.group(3).strip()))
if not cues and not a.png:
    raise SystemExit("no hay cues en " + str(a.cues))

F = ImageFont.truetype(a.fuente, a.tam)
asc, desc = F.getmetrics()


def lineas(txt):
    """Una linea si cabe; si no, dos lineas con el reparto que minimiza la mas ancha (sin palabra huerfana)."""
    pal = txt.split()
    if F.getlength(txt) + 2 * a.pad <= a.maxw * 0.92 or len(pal) < 2:
        return [txt]
    mejor = min(range(1, len(pal)), key=lambda k: max(F.getlength(" ".join(pal[:k])), F.getlength(" ".join(pal[k:]))))
    return [" ".join(pal[:mejor]), " ".join(pal[mejor:])]


def imagen(txt, roja):
    im = Image.new("RGBA", (a.ancho, a.alto), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    L = lineas(txt)
    top = a.cy - len(L) * a.caja_alto / 2
    fondo = FONDO
    tinta = (255, 255, 255, 255)
    for i, l in enumerate(L):
        w = F.getlength(l) + 2 * a.pad
        x0 = (a.ancho - w) / 2
        y0 = top + i * a.caja_alto
        d.rounded_rectangle((x0, y0, x0 + w, y0 + a.caja_alto), radius=a.radio, fill=fondo)
        # centrado vertical por la altura de las minusculas+ascendentes (referencia: texto centrado en la caja)
        bb = F.getbbox("xhg")
        ty = y0 + (a.caja_alto - (bb[3] - bb[1])) / 2 - bb[1] + round(3 * a.ancho / 720.0)
        d.text((x0 + a.pad, ty), l, font=F, fill=tinta)
    return im


if a.png:
    pathlib.Path(a.png).parent.mkdir(parents=True, exist_ok=True)
    imagen(a.texto, a.roja).save(a.png)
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
    imagen(txt, i < a.rojas).save(p)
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
