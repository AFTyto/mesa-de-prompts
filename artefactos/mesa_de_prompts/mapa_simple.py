r"""Mesa de prompts - MAPA DE PLANOS en UNA imagen: un fotograma por plano (el de una carpeta), con su numero, sus tiempos y la frase
en español de ese plano. Sirve para el "mapa limpio" (fotogramas sin rotulos ni subtitulos) y para el "mapa final" (cada personaje en su sitio).

Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json y mapa_guion_cortes.json):
    python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_simple.py --carpeta TOMAS\LIMPIOS --patron "T{n:02d}_limpio_v1.png" \
           --titulo "V623 - mapa limpio" --salida MAPA_LIMPIO.jpg [--cols 5] [--ancho 300] [--ingles]
`--patron` admite {n} (numero de plano). Si un fotograma falta, se marca "sin frame".
"""
import argparse
import json
import pathlib
import textwrap

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("--carpeta", required=True)
ap.add_argument("--patron", required=True)
ap.add_argument("--titulo", default="")
ap.add_argument("--salida", default="MAPA.jpg")
ap.add_argument("--cols", type=int, default=5)
ap.add_argument("--ancho", type=int, default=300)
ap.add_argument("--ingles", action="store_true", help="añade la frase original en inglés")
a = ap.parse_args()

c = json.load(open("cortes_premiere.json", encoding="utf-8"))
INI = c["inicios"]
FIN = INI[1:] + [c["fin"]]
mapa = {x["corte"]: x for x in json.load(open("mapa_guion_cortes.json", encoding="utf-8"))}


def fuente(tam, negrita=False):
    for f in (("arialbd.ttf" if negrita else "arial.ttf"), "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, tam)
        except OSError:
            continue
    return ImageFont.load_default()


F_ID, F_T, F_TIT = fuente(22, True), fuente(17), fuente(30, True)
W, ALTO_IMG = a.ancho, int(a.ancho * 16 / 9)
PAD, ALTO_TXT = 14, 120
n = len(INI)
filas = (n + a.cols - 1) // a.cols
cab = 70 if a.titulo else 14
celda_h = ALTO_IMG + ALTO_TXT
lienzo = Image.new("RGB", (a.cols * (W + PAD) + PAD, cab + filas * (celda_h + PAD) + PAD), (242, 244, 240))
d = ImageDraw.Draw(lienzo)
if a.titulo:
    d.text((PAD, 18), a.titulo, font=F_TIT, fill=(22, 32, 28))
for i in range(1, n + 1):
    col, fila = (i - 1) % a.cols, (i - 1) // a.cols
    x, y = PAD + col * (W + PAD), cab + fila * (celda_h + PAD)
    ruta = pathlib.Path(a.carpeta) / a.patron.format(n=i)
    if ruta.is_file():
        im = Image.open(ruta).convert("RGB")
        im.thumbnail((W, ALTO_IMG))
        lienzo.paste(im, (x + (W - im.width) // 2, y))
    else:
        d.rectangle((x, y, x + W, y + ALTO_IMG), outline=(160, 170, 165))
        d.text((x + 12, y + 12), "sin frame", font=F_T, fill=(120, 130, 125))
    t = f"T{i:02d}"
    d.text((x, y + ALTO_IMG + 4), t, font=F_ID, fill=(22, 32, 28))
    d.text((x + 60, y + ALTO_IMG + 8), f"{INI[i-1]:.1f}-{FIN[i-1]:.1f} s ({FIN[i-1]-INI[i-1]:.1f} s)", font=F_T, fill=(90, 103, 96))
    lineas = []
    for f in mapa.get(t, {}).get("frases", []):
        lineas += f["nuestro"]
        if a.ingles:
            lineas.append("(" + f["original"] + ")")
    texto = " / ".join(lineas) if lineas else "(sin frase)"
    for k, l in enumerate(textwrap.wrap(texto, width=int(W / 8.4))[:4]):
        d.text((x, y + ALTO_IMG + 32 + k * 20), l, font=F_T, fill=(22, 32, 28))
lienzo.save(a.salida, quality=90)
print("escrito", a.salida, lienzo.size, f"{n} planos")
