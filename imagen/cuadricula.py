r"""Recorta una zona de una imagen y le dibuja una cuadricula con coordenadas de la imagen completa, para medir
a ojo las esquinas de un objeto (p. ej. un paquete) antes de ajustarlo con una homografia.

Uso: python cuadricula.py --img A.png --box X0 Y0 X1 Y1 --paso 50 --out grid.jpg [--zoom 1.5]
"""
import argparse

from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("--img", required=True)
ap.add_argument("--box", type=int, nargs=4, required=True)
ap.add_argument("--paso", type=int, default=50)
ap.add_argument("--zoom", type=float, default=1.5)
ap.add_argument("--out", required=True)
a = ap.parse_args()
x0, y0, x1, y1 = a.box
im = Image.open(a.img).convert("RGB").crop((x0, y0, x1, y1))
z = a.zoom
im = im.resize((int(im.width * z), int(im.height * z)), Image.LANCZOS)
d = ImageDraw.Draw(im)
for x in range((x0 // a.paso + 1) * a.paso, x1, a.paso):
    X = (x - x0) * z
    d.line([(X, 0), (X, im.height)], fill=(0, 255, 255), width=1)
    d.text((X + 2, 2), str(x), fill=(255, 255, 0))
for y in range((y0 // a.paso + 1) * a.paso, y1, a.paso):
    Y = (y - y0) * z
    d.line([(0, Y), (im.width, Y)], fill=(0, 255, 255), width=1)
    d.text((2, Y + 2), str(y), fill=(255, 255, 0))
im.save(a.out, quality=92)
print("ok", im.size)
