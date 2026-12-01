"""Ensancha (o estrecha) una franja vertical de una imagen en horizontal, con transicion suave arriba y abajo. Sirve para engrosar un brazo o una pierna
sobre fondo liso sin regenerar nada. Todo lo de fuera de la franja queda igual.
uso: python ensanchar_zona.py <imagen> <salida> <x0> <x1> <y0> <y1> <ancla_x> <factor> [--suavizado=40]
  La franja [x0,x1] x [y0,y1] se escala horizontalmente por <factor> tomando <ancla_x> como punto fijo (el lado que no se mueve).
  factor 1.12 = 12 % mas ancho. Coordenadas en pixeles de la imagen original."""
import sys
import cv2
import numpy as np
from PIL import Image

args = [a for a in sys.argv[1:] if not a.startswith("--")]
suav = int(next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--suavizado=")), 40))
src, out = args[:2]
x0, x1, y0, y1 = map(int, args[2:6])
ax = float(args[6])
f = float(args[7])
im = np.asarray(Image.open(src).convert("RGB"))
h, w, _ = im.shape
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
# peso vertical: 1 en el centro de la franja, baja a 0 en suav pixeles de los bordes en y
wy = np.clip(np.minimum((yy - y0) / suav, (y1 - yy) / suav), 0, 1)
fy = 1.0 + (f - 1.0) * wy
mapx = np.where((xx >= x0) & (xx <= x1), ax + (xx - ax) / fy, xx).astype(np.float32)
res = cv2.remap(im, mapx, yy, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
Image.fromarray(res).save(out)
print("guardado", out)
