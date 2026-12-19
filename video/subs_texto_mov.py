r"""Subtitulos de texto blanco con contorno negro (sin caja) en un .mov ProRes 4444 con alfa, desde un .srt. Todo parametrizado para copiar el estilo
medido de un original (V812: Poppins Medium 41, contorno 3, centro al 67,6 % de la altura, paso 42,5, ancho max 460, sobre 720x1280; todo se escala por ancho/720).
Cambio de cue = salto limpio. Una linea; si no cabe en --maxw pasa a dos (primera linea lo mas llena posible).
Uso (raiz del repo):
  python herramientas/video/subs_texto_mov.py --srt x.srt --salida x.mov --dur 125.72 --fps 25 --ancho 1080 --alto 1920 [--fuente Poppins-Medium.ttf --tam 41 --contorno 3 --cy 0.6758 --paso 42.5 --maxw 560]
  --png prueba.png --texto-prueba "frase"  -> solo un PNG de prueba.
Coste: 0 $ (CPU)."""
import sys as _s, pathlib as _pl
_s.path.insert(0, str(_pl.Path(__file__).resolve().parents[1] / '_comun'))
from salida_segura import libre as _libre
import argparse, itertools, pathlib, re, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont
ap = argparse.ArgumentParser()
ap.add_argument("--srt"); ap.add_argument("--salida"); ap.add_argument("--dur", type=float)
ap.add_argument("--fps", type=float, default=25); ap.add_argument("--ancho", type=int, default=1080); ap.add_argument("--alto", type=int, default=1920)
ap.add_argument("--fuente", default="Poppins-Medium.ttf"); ap.add_argument("--tam", type=float, default=41); ap.add_argument("--contorno", type=float, default=3.4)
ap.add_argument("--cy", type=float, default=0.6711); ap.add_argument("--paso", type=float, default=42.5); ap.add_argument("--maxw", type=float, default=560)
ap.add_argument("--png"); ap.add_argument("--texto-prueba", dest="texto_prueba")
a = ap.parse_args()
K = a.ancho / 720.0
F = ImageFont.truetype("C:/Windows/Fonts/" + a.fuente, a.tam * K)
STROKE, PITCH, CY, MAXW = a.contorno * K, a.paso * K, a.cy * a.alto, a.maxw * K

def lineas(txt):
    pal = txt.split()
    if F.getlength(txt) <= MAXW or len(pal) < 2: return [txt]
    mejor = None
    for c in range(1, len(pal)):
        ls = [" ".join(pal[:c]), " ".join(pal[c:])]
        ws = [F.getlength(l) for l in ls]
        if max(ws) <= MAXW:
            clave = -ws[0]
            if mejor is None or clave < mejor[0]: mejor = (clave, ls)
    if mejor: return mejor[1]
    c = len(pal) // 2
    return [" ".join(pal[:c]), " ".join(pal[c:])]

def imagen(txt):
    im = Image.new("RGBA", (a.ancho, a.alto), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    L = lineas(txt)
    for i, l in enumerate(L):
        y = CY + (i - (len(L) - 1) / 2) * PITCH
        d.text((a.ancho / 2, y), l, font=F, fill=(255, 255, 255, 255), anchor="mm", stroke_width=round(STROKE), stroke_fill=(0, 0, 0, 255))
    return im

if a.png:
    imagen(a.texto_prueba).save(a.png); raise SystemExit(0)

def seg(t):
    h, m, s = t.replace(",", ".").split(":"); return int(h) * 3600 + int(m) * 60 + float(s)
cues = []
for b in pathlib.Path(a.srt).read_text(encoding="utf-8-sig").replace("\r", "").strip().split("\n\n"):
    l = b.split("\n"); s, e = l[1].split(" --> "); cues.append((seg(s), seg(e), " ".join(l[2:])))
tmp = pathlib.Path(tempfile.mkdtemp(prefix="subs_txt_"))
vacio = tmp / "vacio.png"; Image.new("RGBA", (a.ancho, a.alto), (0, 0, 0, 0)).save(vacio)
fr = 1.0 / a.fps; nf = lambda s: round(s * a.fps)
lista, pos = [], 0
for i, (s, e, txt) in enumerate(cues):
    fi, ff = nf(s), nf(e)
    if fi > pos: lista.append((vacio, (fi - pos) * fr))
    p = tmp / f"c{i:03d}.png"; imagen(txt).save(p); lista.append((p, (ff - fi) * fr)); pos = ff
total = nf(a.dur)
if total > pos: lista.append((vacio, (total - pos) * fr))
lista[0] = (lista[0][0], lista[0][1] + 0.02); lista[-1] = (lista[-1][0], max(lista[-1][1] - 0.02, fr))
txtc = tmp / "lista.txt"
with open(txtc, "w", encoding="utf-8") as f:
    for p, dd in lista: f.write(f"file '{p.as_posix()}'\nduration {dd:.6f}\n")
    f.write(f"file '{lista[-1][0].as_posix()}'\n")
salida = _libre(a.salida); salida.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(txtc), "-r", str(a.fps), "-vf", "format=yuva444p10le",
                "-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le", "-vendor", "apl0", "-frames:v", str(total), str(salida)], check=True)
print(f"{len(cues)} cues -> {salida} ({salida.stat().st_size/1e6:.1f} MB, {total} fotogramas)")
