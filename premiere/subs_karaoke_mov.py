r"""Subtitulos KARAOKE animados en un .mov con ALPHA (ProRes 4444) para importar en Premiere sobre la secuencia.
La palabra que suena se resalta con otro color (solo la actual, como el original) y el resto va en blanco. SIN sombra ni trazo: la sombra se pone en Premiere.

Uso (desde la raiz del repo):
    python herramientas\premiere\subs_karaoke_mov.py --cues cues.json --salida salida.mov [--ancho 720 --alto 1280 --fps 24000/1001]
        [--fuente trabajo\_tools\fonts\ProximaNova-Bold.otf --tam 56 --resalte "#D8AE72" --centro-y 841 --ancho-max 620 --duracion 21.4797745]
cues.json = {"cues": [{"palabras": [{"t": "Oigan,", "s": 0.0}, {"t": "estas", "s": 0.52}, ...], "fin": 1.08}, ...]}
  - "s" = segundos en los que EMPIEZA a sonar la palabra (la palabra queda resaltada hasta que empieza la siguiente; la ultima, hasta "fin").
  - El cue entra con su primera palabra y sale en "fin" (si falta, con el inicio del cue siguiente; el ultimo, en --duracion).
Sincronia: todos los tiempos se redondean HACIA ADELANTE a la rejilla de fotogramas (los subtitulos nunca aparecen antes que la voz). Si un cue cabe mal en una linea
se parte en 2 lineas equilibradas. Salida: ProRes 4444 yuva444p10le, Rec.709, mismo tamano y fps que la secuencia (hay que pasarlos iguales), empieza en el segundo 0.
"""
import argparse
import json
import math
import pathlib
import subprocess
import sys
from fractions import Fraction

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--cues", required=True)
ap.add_argument("--salida", required=True)
ap.add_argument("--ancho", type=int, default=720)
ap.add_argument("--alto", type=int, default=1280)
ap.add_argument("--fps", default="24000/1001")
ap.add_argument("--fuente", default="trabajo/_tools/fonts/ProximaNova-Bold.otf")
ap.add_argument("--tam", type=int, default=56)
ap.add_argument("--color", default="#FFFFFF")
ap.add_argument("--resalte", default="#D8AE72")
ap.add_argument("--centro-y", type=int, default=841)
ap.add_argument("--ancho-max", type=int, default=620)
ap.add_argument("--interlineado", type=float, default=1.12)
ap.add_argument("--caja", action="store_true", help="la palabra activa lleva una caja (rectangulo redondeado) del color --resalte detras, y el texto sigue en --color (como el original de V655)")
ap.add_argument("--trazo", type=int, default=0, help="grosor del trazo negro del texto en px (0 = sin trazo)")
ap.add_argument("--mayus", action="store_true", help="todo el texto en MAYUSCULAS")
ap.add_argument("--pad-x", type=int, default=14); ap.add_argument("--pad-y", type=int, default=2); ap.add_argument("--radio", type=int, default=12)
ap.add_argument("--duracion", type=float, required=True, help="duracion total de la secuencia en segundos (el mov dura exactamente eso, en fotogramas)")
a = ap.parse_args()

FPS = Fraction(a.fps)
NF = math.ceil(a.duracion * FPS - Fraction(1, 1000))
W, H = a.ancho, a.alto


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


C_BASE, C_RES = rgb(a.color), rgb(a.resalte)
FONT = ImageFont.truetype(a.fuente, a.tam)


def frame_de(seg):
    """fotograma en el que entra algo que empieza en 'seg' segundos: redondeo hacia adelante"""
    return int(math.ceil(Fraction(seg).limit_denominator(100000) * FPS - Fraction(1, 10000)))


cues = json.loads(pathlib.Path(a.cues).read_text(encoding="utf-8-sig"))["cues"]
if a.mayus:
    for c in cues:
        for w in c["palabras"]:
            w["t"] = w["t"].upper()
for i, c in enumerate(cues):
    c["f0"] = frame_de(c["palabras"][0]["s"])
for i, c in enumerate(cues):
    if c.get("fin") is not None:
        c["f1"] = frame_de(c["fin"])
    elif i + 1 < len(cues):
        c["f1"] = cues[i + 1]["f0"]
    else:
        c["f1"] = NF
    c["f1"] = min(c["f1"], NF)
    for k, w in enumerate(c["palabras"]):
        w["f"] = max(c["f0"], frame_de(w["s"]))

medida = ImageDraw.Draw(Image.new("L", (4, 4)))


def ancho_txt(t):
    return medida.textlength(t, font=FONT)


def lineas_de(palabras):
    """reparte las palabras en 1 linea si caben, o en 2 equilibradas (indices de palabra)"""
    txt = " ".join(w["t"] for w in palabras)
    if ancho_txt(txt) <= a.ancho_max or len(palabras) < 2:
        return [list(range(len(palabras)))]
    mejor = None
    for k in range(1, len(palabras)):
        l1 = " ".join(w["t"] for w in palabras[:k])
        l2 = " ".join(w["t"] for w in palabras[k:])
        m = max(ancho_txt(l1), ancho_txt(l2))
        if mejor is None or m < mejor[0]:
            mejor = (m, k)
    k = mejor[1]
    return [list(range(k)), list(range(k, len(palabras)))]


def pinta_caja(c, activa):
    """modo --caja/--trazo: caja del color de resalte tras la palabra activa, trazo negro y texto encima"""
    pal = c["palabras"]
    lins = lineas_de(pal)
    alto_l = a.tam * a.interlineado
    y0 = a.centro_y - alto_l * len(lins) / 2
    caja = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    m_trazo = Image.new("L", (W, H), 0)
    m_texto = Image.new("L", (W, H), 0)
    d_caja, d_tr, d_tx = ImageDraw.Draw(caja), ImageDraw.Draw(m_trazo), ImageDraw.Draw(m_texto)
    for li, idxs in enumerate(lins):
        txt = " ".join(pal[j]["t"] for j in idxs)
        x0 = (W - ancho_txt(txt)) / 2
        y = y0 + li * alto_l
        for pos, j in enumerate(idxs):
            prefijo = " ".join(pal[q]["t"] for q in idxs[:pos]) + (" " if pos else "")
            x = x0 + ancho_txt(prefijo)
            if a.caja and j == activa:
                _t = Image.new("L", (int(a.tam * 2), int(a.tam * 2)), 0)
                ImageDraw.Draw(_t).text((0, 0), "H", font=FONT, fill=255)
                _, ct, _, cb = _t.getbbox()   # tinta real de una versalita: la caja no depende de acentos ni de la palabra
                ancho_p = ancho_txt(pal[j]["t"])
                d_caja.rounded_rectangle((x - a.pad_x, y + ct - a.pad_y, x + ancho_p + a.pad_x, y + cb + a.pad_y), radius=a.radio, fill=C_RES + (255,))
            if a.trazo:
                d_tr.text((x, y), pal[j]["t"], font=FONT, fill=255, stroke_width=a.trazo, stroke_fill=255)
            d_tx.text((x, y), pal[j]["t"], font=FONT, fill=255)
    capa = caja
    if a.trazo:
        negro = Image.new("RGBA", (W, H), (0, 0, 0, 0)); negro.putalpha(m_trazo)
        capa = Image.alpha_composite(capa, negro)
    blanco = Image.new("RGBA", (W, H), C_BASE + (0,)); blanco.putalpha(m_texto)
    if not a.caja:
        res = Image.new("RGBA", (W, H), C_RES + (0,))
        m_res = Image.new("L", (W, H), 0)
        # texto activo en color de resalte (modo sin caja)
        d2 = ImageDraw.Draw(m_res)
        for li, idxs in enumerate(lins):
            txt = " ".join(pal[j]["t"] for j in idxs); x0 = (W - ancho_txt(txt)) / 2; y = y0 + li * alto_l
            for pos, j in enumerate(idxs):
                if j == activa:
                    pre = " ".join(pal[q]["t"] for q in idxs[:pos]) + (" " if pos else "")
                    d2.text((x0 + ancho_txt(pre), y), pal[j]["t"], font=FONT, fill=255)
        res.putalpha(m_res)
        capa = Image.alpha_composite(capa, blanco); capa = Image.alpha_composite(capa, res)
    else:
        capa = Image.alpha_composite(capa, blanco)
    return capa.tobytes()


def pinta(c, activa):
    if a.caja or a.trazo:
        return pinta_caja(c, activa)
    """capa RGBA del cue con la palabra 'activa' resaltada (indice) sin franjas oscuras en el borde: mascara por color + alpha_composite"""
    pal = c["palabras"]
    lins = lineas_de(pal)
    alto_l = a.tam * a.interlineado
    y0 = a.centro_y - alto_l * len(lins) / 2
    masc = {C_BASE: Image.new("L", (W, H), 0), C_RES: Image.new("L", (W, H), 0)}
    for li, idxs in enumerate(lins):
        txt = " ".join(pal[j]["t"] for j in idxs)
        x0 = (W - ancho_txt(txt)) / 2
        y = y0 + li * alto_l
        for pos, j in enumerate(idxs):
            prefijo = " ".join(pal[q]["t"] for q in idxs[:pos]) + (" " if pos else "")
            x = x0 + ancho_txt(prefijo)
            col = C_RES if j == activa else C_BASE
            ImageDraw.Draw(masc[col]).text((x, y), pal[j]["t"], font=FONT, fill=255)
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for col, m in masc.items():
        solido = Image.new("RGBA", (W, H), col + (0,))
        solido.putalpha(m)
        capa = Image.alpha_composite(capa, solido)
    return capa.tobytes()


vacio = bytes(W * H * 4)
cache = {}


def bytes_frame(f):
    for ci, c in enumerate(cues):
        if c["f0"] <= f < c["f1"]:
            activa = 0
            for k, w in enumerate(c["palabras"]):
                if w["f"] <= f:
                    activa = k
            clave = (ci, activa)
            if clave not in cache:
                cache[clave] = pinta(c, activa)
            return cache[clave]
    return vacio


out = pathlib.Path(a.salida)
out.parent.mkdir(parents=True, exist_ok=True)
cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", a.fps, "-i", "-",
       "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuva444p10le",
       "-c:v", "prores_ks", "-profile:v", "4444", "-alpha_bits", "16", "-vendor", "apl0", "-pix_fmt", "yuva444p10le",
       "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-r", a.fps, str(out)]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for f in range(NF):
    p.stdin.write(bytes_frame(f))
p.stdin.close()
if p.wait() != 0:
    sys.exit("ffmpeg fallo")
print(f"OK {out} | {NF} fotogramas a {a.fps} ({float(NF / FPS):.3f} s) | {len(cues)} cues | resalte {a.resalte} | fuente {pathlib.Path(a.fuente).name} {a.tam}px")
for c in cues:
    print(f"  f{c['f0']:>4}-{c['f1']:>4} ({float(c['f0'] / FPS):6.3f}-{float(c['f1'] / FPS):6.3f} s) {' '.join(w['t'] for w in c['palabras'])}")
