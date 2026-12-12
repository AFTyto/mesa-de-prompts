r"""Subtitulos con el estilo EXACTO del original de V735 (medido sobre REF/V735_Reference.mp4, 720x1280) en un .mov ProRes 4444 con transparencia.
Dos estilos, como el original:
  - HOOK (primer cue): caja blanca redondeada (x 36-683, y 618-773 sobre 720x1280), texto negro Montserrat Medium 41, 3 lineas centradas, paso de linea 44, con emoji.
  - CUERPO: texto blanco con contorno negro fino (2 px), Montserrat Medium 40, 2 lineas centradas, paso de linea 42, centro del bloque al 70 % de la altura (y 895 sobre 1280).
Todo se escala si --ancho/--alto no son 720x1280. Cambio de cue = salto limpio.
Entrada: un *_cues.txt de subs_karaoke_mov.py ('h:mm:ss.cc -> h:mm:ss.cc  texto'); --agrupar junta los cues de 1-4 palabras en cues de 2 lineas (5-8 palabras, cortes por sentido).
  python herramientas/video/subs_original_mov.py --cues x_cues.txt --agrupar --hook-hasta 3.83 --hook-texto "..." --salida V735_ES_subs_original.mov --dur 114.708 --fps 24
Coste: solo CPU, 0 $."""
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
ap.add_argument("--cues", required=True)
ap.add_argument("--salida", required=True)
ap.add_argument("--dur", type=float, required=True)
ap.add_argument("--fps", type=float, default=24)
ap.add_argument("--ancho", type=int, default=720)
ap.add_argument("--alto", type=int, default=1280)
ap.add_argument("--agrupar", action="store_true")
ap.add_argument("--hook-hasta", type=float, default=0, help="los cues que acaban antes de este segundo forman UN cue de hook (caja blanca)")
ap.add_argument("--hook-texto", default=None, help="texto del hook (\\n no hace falta); '@E@' = emoji")
ap.add_argument("--emoji", default="\U0001F346")
ap.add_argument("--cuerpo-tam", type=int, default=0, help="0 = calibrado")
ap.add_argument("--png", default=None, help="solo un PNG de prueba con --texto-prueba")
ap.add_argument("--texto-prueba", default=None)
ap.add_argument("--prueba-hook", action="store_true")
a = ap.parse_args()
K = a.ancho / 720.0
FD = "C:/Windows/Fonts/"
F_HOOK = ImageFont.truetype(FD + "Montserrat-Medium.ttf", round(41 * K))
BODY_SIZE = a.cuerpo_tam or round(40 * K)
F_BODY = ImageFont.truetype(FD + "Montserrat-Medium.ttf", BODY_SIZE)
F_EMO = ImageFont.truetype("C:/Windows/Fonts/seguiemj.ttf", 109)   # solo se usa a 109 y se reescala
PITCH_HOOK, PITCH_BODY, STROKE = 44 * K, 42 * K, max(2, round(2 * K))
BOX = (36 * K, 618 * K, 683 * K, 773 * K)
CY_BODY = 892 * K
MAXW_BODY = 560 * K
MAXW_HOOK = 605 * K


def seg(t):
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


cues = []
for ln in pathlib.Path(a.cues).read_text(encoding="utf-8").splitlines():
    m = re.match(r"(\d+:\d\d:\d\d\.\d+)\s*->\s*(\d+:\d\d:\d\d\.\d+)\s{2}(.+)$", ln)
    if m:
        cues.append([seg(m.group(1)), seg(m.group(2)), m.group(3).strip()])
NUM = {"cuarenta y dos": "42"}
for c in cues:
    for k, v in NUM.items():
        c[2] = re.sub(k, v, c[2], flags=re.I)


def agrupar(cs):
    """Cues de 2 lineas por sentido: nunca cruzan un punto; un final de frase de 1-2 palabras se pega a su cue anterior."""
    out, cur = [], None
    for s, e, t in cs:
        if cur is None:
            cur = [s, e, t]
            continue
        n = len(cur[2].split())
        fin = cur[2].rstrip()[-1] in ".?!:"
        coma = cur[2].rstrip().endswith(",")
        hueco = s - cur[1] > 0.45
        cola = (len(t.split()) <= 2 and t.rstrip()[-1] in ".?!" and len(cur[2]) + 1 + len(t) <= 52 and (e - cur[0]) <= 4.2)
        largo = (e - cur[0]) > 3.4 or n + len(t.split()) > 8 or len(cur[2]) + 1 + len(t) > 44
        if hueco or fin or (largo and not cola) or (coma and n >= 5):
            out.append(cur)
            cur = [s, e, t]
        else:
            cur[1] = e
            cur[2] += " " + t
    if cur:
        out.append(cur)
    return out


hook = None
if a.hook_hasta:
    hs = [c for c in cues if c[1] <= a.hook_hasta + 0.01]
    cues = [c for c in cues if c[1] > a.hook_hasta + 0.01]
    texto = a.hook_texto or " ".join(c[2] for c in hs)
    hook = [hs[0][0], hs[-1][1], texto]
if a.agrupar:
    cues = agrupar(cues)
if hook:
    cues.insert(0, hook)
# sin huecos entre cues (regla de subtitulos): si la pausa es de <= 0.9 s el cue se mantiene hasta que entra el siguiente (max 6 s)
for i in range(len(cues) - 1):
    if 0 < cues[i + 1][0] - cues[i][1] <= 0.9 and cues[i + 1][0] - cues[i][0] <= 6:
        cues[i][1] = cues[i + 1][0]


def ancho(f, t):
    if "\U0001F346" in t:
        pre, post = t.split("\U0001F346", 1)
        return f.getlength(pre) + 46 * K + f.getlength(post)
    return f.getlength(t)


def lineas(txt, f, maxw, maxl):
    """Primera linea lo mas llena posible (como el original), con el menor numero de lineas; el resto equilibrado."""
    import itertools
    pal = txt.split()
    if ancho(f, txt) <= maxw or len(pal) < 2:
        return [txt]
    for n in range(2, maxl + 1):
        mejor = None
        for cortes in itertools.combinations(range(1, len(pal)), n - 1):
            idx = (0,) + cortes + (len(pal),)
            ls = [" ".join(pal[idx[i]:idx[i + 1]]) for i in range(n)]
            ws = [ancho(f, l) for l in ls]
            if max(ws) <= maxw:
                clave = (-ws[0] + 0.5 * (max(ws[1:]) - min(ws[1:])) if n > 2 else -ws[0])
                if mejor is None or clave < mejor[0]:
                    mejor = (clave, ls)
        if mejor:
            return mejor[1]
    return lineas_voraz(pal, f, maxw)


def lineas_voraz(pal, f, maxw):
    ls, cur = [], ""
    for p in pal:
        t = (cur + " " + p).strip()
        if ancho(f, t) <= maxw or not cur:
            cur = t
        else:
            ls.append(cur)
            cur = p
    ls.append(cur)
    return ls


def dibuja(d, im, x_centro, y_base_cap, linea, f, fill, stroke=0, strokefill=None):
    """Dibuja una linea centrada; el emoji (si lo hay) se pega como imagen."""
    if "\U0001F346" in linea:
        pre, post = linea.split("\U0001F346", 1)
        wpre, wpost, we = f.getlength(pre), f.getlength(post), 40 * K
        x0 = x_centro - (wpre + we + wpost) / 2
        d.text((x0, y_base_cap), pre, font=f, fill=fill, stroke_width=stroke, stroke_fill=strokefill)
        emo = Image.new("RGBA", (136, 128), (0, 0, 0, 0))
        ImageDraw.Draw(emo).text((0, 0), "\U0001F346", font=F_EMO, embedded_color=True)
        bb = emo.getbbox()
        if bb:
            emo = emo.crop(bb)
            h = round(40 * K)
            emo = emo.resize((max(1, round(emo.width * h / emo.height)), h), Image.LANCZOS)
            im.alpha_composite(emo, (round(x0 + wpre + (we - emo.width) / 2), round(y_base_cap + 5 * K)))
        d.text((x0 + wpre + we, y_base_cap), post, font=f, fill=fill, stroke_width=stroke, stroke_fill=strokefill)
    else:
        w = f.getlength(linea)
        d.text((x_centro - w / 2, y_base_cap), linea, font=f, fill=fill, stroke_width=stroke, stroke_fill=strokefill)


def imagen(txt, es_hook):
    im = Image.new("RGBA", (a.ancho, a.alto), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = a.ancho / 2
    if es_hook:
        d.rounded_rectangle(BOX, radius=round(22 * K), fill=(255, 255, 255, 255))
        L = lineas(txt, F_HOOK, MAXW_HOOK, 3)
        top = (BOX[1] + BOX[3]) / 2 - len(L) * PITCH_HOOK / 2
        for i, l in enumerate(L):
            dibuja(d, im, cx, top + i * PITCH_HOOK - 3 * K, l, F_HOOK, (0, 0, 0, 255))
    else:
        L = lineas(txt, F_BODY, MAXW_BODY, 2)
        top = CY_BODY - len(L) * PITCH_BODY / 2
        for i, l in enumerate(L):
            dibuja(d, im, cx, top + i * PITCH_BODY - 3 * K, l, F_BODY, (255, 255, 255, 255), STROKE, (0, 0, 0, 255))
    return im


if a.png:
    imagen(a.texto_prueba, a.prueba_hook).save(a.png)
    raise SystemExit(0)

tmp = pathlib.Path(tempfile.mkdtemp(prefix="subs_orig_"))
vacio = tmp / "vacio.png"
Image.new("RGBA", (a.ancho, a.alto), (0, 0, 0, 0)).save(vacio)
fr = 1.0 / a.fps
nf = lambda s: round(s * a.fps)
lista, pos = [], 0
for i, (s, e, txt) in enumerate(cues):
    fi, ff = nf(s), nf(e)
    if fi > pos:
        lista.append((vacio, (fi - pos) * fr))
    p = tmp / f"c{i:03d}.png"
    imagen(txt, hook is not None and i == 0).save(p)
    lista.append((p, (ff - fi) * fr))
    pos = ff
total = nf(a.dur)
if total > pos:
    lista.append((vacio, (total - pos) * fr))
lista[0] = (lista[0][0], lista[0][1] + 0.02)
lista[-1] = (lista[-1][0], max(lista[-1][1] - 0.02, fr))
txtc = tmp / "lista.txt"
with open(txtc, "w", encoding="utf-8") as f:
    for p, dd in lista:
        f.write(f"file '{p.as_posix()}'\nduration {dd:.6f}\n")
    f.write(f"file '{lista[-1][0].as_posix()}'\n")
salida = _libre(a.salida)
salida.parent.mkdir(parents=True, exist_ok=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(txtc), "-r", str(a.fps), "-vf", "format=yuva444p10le",
                "-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le", "-vendor", "apl0", "-frames:v", str(total), str(salida)], check=True)
with open(salida.with_suffix(".cues.txt"), "w", encoding="utf-8") as f:
    for s, e, t in cues:
        f.write(f"{int(s//3600)}:{int(s%3600//60):02d}:{s%60:05.2f} -> {int(e//3600)}:{int(e%3600//60):02d}:{e%60:05.2f}  {t}\n")
print(f"{len(cues)} cues -> {salida} ({salida.stat().st_size/1e6:.1f} MB, {total} fotogramas)")
