r"""Placa final de anuncio (titulo de marca + cajas con check + CTA neon con flechas) en .mov ProRes 4444 CON ALFA.
Clon de la placa de cierre de un anuncio de referencia (V569): mismas posiciones, ritmo y animaciones, con el copy de Selvia.

Uso (desde la raiz del repo):
  python herramientas/video/placa_final_alfa.py <salida.mov> [--copy copy.json] [--dur 14.03] [--fps 25] [--ancho 1080 --alto 1920]
Sin --copy usa el copy de Selvia de V569. El JSON puede traer: titulo, cajas (3 listas de 2 lineas), cta (2 lineas).
Tiempos (segundos desde el inicio de la placa; los de V569: placa empieza en 340,5 s del original):
  titulo 0-... | caja1 3,75 | caja2 5,0 | caja3 5,6 | CTA 6,7 | flechas 7,2 | titulo y cajas salen a 11,9 | CTA+flechas hasta el final.
Fuentes: Montserrat ExtraBold (titulo y CTA) y Poppins Regular (cajas), de C:\Windows\Fonts.
La referencia mide 720x1274; las coordenadas estan en ese espacio y se escalan al lienzo de salida.
"""
import sys as _s, pathlib as _pl
_s.path.insert(0, str(_pl.Path(__file__).resolve().parents[1] / '_comun'))
from salida_segura import libre as _libre
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

F = Path(r"C:\Windows\Fonts")
FONT_T = F / "Montserrat-ExtraBold.ttf"
FONT_B = F / "Poppins-Regular.ttf"
VERDE = (34, 197, 94)
NEON = (46, 255, 46)

COPY = {
    "titulo": "SELVIA",
    "cajas": [["Con ajenjo y 18 ingredientes", "Limpieza antiparasitaria"],
              ["Protocolo de 10 días: 2 cápsulas", "blandas antes del desayuno"],
              ["Toca el enlace.", "Empieza mañana mismo."]],
    "cta": ["VER", "DISPONIBILIDAD"],
}
# (x0, y0, x1, y1) de cada caja en el espacio 720x1274 de la referencia
CAJAS = [(147, 344, 573, 432), (140, 473, 565, 564), (242, 604, 458, 688)]
T_CAJA = [3.75, 5.0, 5.6]
T_CTA, T_FLECHA, T_SALEN = 6.7, 7.2, 11.9

args = sys.argv[1:]
pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--copy", "--dur", "--fps", "--ancho", "--alto"))]
opt = lambda n, d: type(d)(args[args.index(n) + 1]) if n in args else d
if len(pos) != 1:
    raise SystemExit(__doc__)
salida = _libre(pos[0])
if "--copy" in args:
    COPY = json.load(open(opt("--copy", ""), encoding="utf-8"))
DUR, FPS, W, H = opt("--dur", 14.03), opt("--fps", 25), opt("--ancho", 1080), opt("--alto", 1920)
S = W / 720.0
OFFY = (H - 1274 * S) / 2.0
X = lambda v: v * S
Y = lambda v: v * S + OFFY


def fuente(ruta, px):
    return ImageFont.truetype(str(ruta), max(8, int(round(px))))


def ajusta(draw, texto, ruta, px, ancho_max):
    px = px
    while px > 8:
        f = fuente(ruta, px)
        if draw.textlength(texto, font=f) <= ancho_max:
            return f
        px -= 1
    return fuente(ruta, 8)


def ease_out(t):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** 3


def capa_vacia():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def pega(base, capa, alfa=1.0):
    if alfa < 1.0:
        a = capa.getchannel("A").point(lambda v: int(v * alfa))
        capa = capa.copy()
        capa.putalpha(a)
    base.alpha_composite(capa)


def escala_capa(capa, esc, cx, cy):
    """Escala una capa alrededor de (cx, cy)."""
    if abs(esc - 1.0) < 1e-3:
        return capa
    w, h = capa.size
    r = capa.resize((max(1, int(w * esc)), max(1, int(h * esc))), Image.LANCZOS)
    out = capa_vacia()
    out.alpha_composite(r, (int(cx - cx * esc), int(cy - cy * esc)))
    return out


def dibuja_check(d, cx, cy, r, modo):
    """modo 0 = punto, 1 = circulo verde con check."""
    if modo == 0:
        d.ellipse([cx - r * 0.25, cy - r * 0.25, cx + r * 0.25, cy + r * 0.25], fill=VERDE)
        return
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=VERDE)
    w = max(2, int(r * 0.22))
    d.line([(cx - r * 0.45, cy + r * 0.02), (cx - r * 0.1, cy + r * 0.38), (cx + r * 0.5, cy - r * 0.32)], fill=(255, 255, 255), width=w, joint="curve")


def capa_titulo():
    c = capa_vacia()
    d = ImageDraw.Draw(c)
    f = ajusta(d, COPY["titulo"], FONT_T, X(62), X(352))
    d.text((W / 2, Y(208)), COPY["titulo"], font=f, fill=(255, 255, 255, 255), anchor="mm")
    return c


def capa_caja(i):
    """La caja se ajusta al texto (fuente fija, como la referencia) y se centra donde estaba la original."""
    x0, y0, x1, y1 = CAJAS[i]
    c = capa_vacia()
    d = ImageDraw.Draw(c)
    lin = COPY["cajas"][i]
    f = fuente(FONT_B, X(31))
    r = f.size * 0.42
    w0, w1 = d.textlength(lin[0], font=f), d.textlength(lin[1], font=f)
    icono = r * 2.5
    ancho = max(w0 + icono, w1) + X(34)
    cx = W / 2 + X((x0 + x1) / 2 - 360)
    bx0, bx1 = cx - ancho / 2, cx + ancho / 2
    d.rectangle([bx0, Y(y0), bx1, Y(y1)], fill=(255, 255, 255, 255))
    cy = (Y(y0) + Y(y1)) / 2
    gap = f.size * 1.18
    ys = [cy - gap / 2, cy + gap / 2]
    tx = cx + icono / 2
    d.text((tx, ys[0]), lin[0], font=f, fill=(20, 20, 20, 255), anchor="mm")
    d.text((cx, ys[1]), lin[1], font=f, fill=(20, 20, 20, 255), anchor="mm")
    icx = tx - w0 / 2 - r * 1.25
    return c, (icx, ys[0], r)


def capa_cta():
    c = capa_vacia()
    d = ImageDraw.Draw(c)
    a, b = COPY["cta"]
    fb = ajusta(d, b, FONT_T, X(48), X(340))
    fa = fuente(FONT_T, fb.size)
    d.text((W / 2, Y(760)), a, font=fa, fill=(255, 255, 255, 255), anchor="mm")
    d.text((W / 2, Y(819)), b, font=fb, fill=(255, 255, 255, 255), anchor="mm")
    texto = c.copy()
    neon = Image.new("RGBA", (W, H), NEON + (0,))
    neon.putalpha(c.getchannel("A"))
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for rad, fuerza in ((int(X(26)), 0.95), (int(X(12)), 0.9), (int(X(5)), 0.8)):
        g = neon.filter(ImageFilter.GaussianBlur(rad))
        g.putalpha(g.getchannel("A").point(lambda v, k=fuerza: min(255, int(v * 3.2 * k))))
        halo.alpha_composite(g)
    halo.alpha_composite(texto)
    return halo


def capa_flechas(fase):
    """Doble chevron que baja con rebote; fase en [0,1)."""
    c = capa_vacia()
    d = ImageDraw.Draw(c)
    bob = math.sin(fase * 2 * math.pi)
    cx, cy = W / 2, Y(900) + bob * X(7)
    ancho, alto, grosor = X(36), X(22), max(4, int(X(14)))
    for k, dy in enumerate((-X(17), X(11))):
        y = cy + dy
        d.line([(cx - ancho, y - alto / 2), (cx, y + alto / 2), (cx + ancho, y - alto / 2)], fill=(255, 255, 255, 255), width=grosor, joint="curve")
    glow = c.copy()
    neon = Image.new("RGBA", (W, H), NEON + (0,))
    neon.putalpha(glow.getchannel("A"))
    g = neon.filter(ImageFilter.GaussianBlur(int(X(10))))
    g.putalpha(g.getchannel("A").point(lambda v: min(255, int(v * 1.6))))
    out = capa_vacia()
    out.alpha_composite(g)
    out.alpha_composite(c)
    return out


titulo = capa_titulo()
cajas = [capa_caja(i) for i in range(3)]
cta = capa_cta()
n = int(round(DUR * FPS))
salida.parent.mkdir(parents=True, exist_ok=True)
ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-vendor", "apl0", str(salida)], stdin=subprocess.PIPE)
for k in range(n):
    t = k / FPS
    fr = capa_vacia()
    if t < T_SALEN:
        fade_salida = 1.0 if t < T_SALEN - 0.12 else max(0.0, (T_SALEN - t) / 0.12)
        # titulo: aparece en 0,25 s con un pequeno pop
        e = ease_out(t / 0.3)
        pega(fr, escala_capa(titulo, 0.9 + 0.1 * e, W / 2, Y(208)), e * fade_salida)
        for i, (capa, (icx, icy, r)) in enumerate(cajas):
            ti = t - T_CAJA[i]
            if ti < 0:
                continue
            e = ease_out(ti / 0.18)
            cx = W / 2 + X((CAJAS[i][0] + CAJAS[i][2]) / 2 - 360)
            cy = (Y(CAJAS[i][1]) + Y(CAJAS[i][3])) / 2
            c2 = capa.copy()
            d = ImageDraw.Draw(c2)
            # el icono parpadea: punto -> check (a los 0,12 s) -> check fijo
            modo = 0 if ti < 0.12 else 1
            dibuja_check(d, icx, icy, r, modo)
            pega(fr, escala_capa(c2, 0.92 + 0.08 * e, cx, cy), e * fade_salida)
    if t >= T_CTA:
        tc = t - T_CTA
        e = ease_out(tc / 0.35)
        cola = 1.0 if t < DUR - 0.2 else max(0.0, (DUR - t) / 0.2)
        pega(fr, cta, e * cola)
        if t >= T_FLECHA:
            pega(fr, capa_flechas(((t - T_FLECHA) / 0.9) % 1.0), ease_out((t - T_FLECHA) / 0.25) * cola)
    ff.stdin.write(np.asarray(fr).tobytes())
ff.stdin.close()
ff.wait()
print("LISTO", salida, f"{n} fotogramas, {n / FPS:.2f} s, {W}x{H}, {FPS} fps, ProRes 4444 con alfa")
