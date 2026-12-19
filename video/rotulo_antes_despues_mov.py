"""Rotulo «antes -> despues» del hook de V791 (clon del original ROVINA R1): caja roja a la izquierda,
flecha blanca y caja verde a la derecha, texto blanco condensado en 2 lineas, sobre la mesa.
Medido sobre V791_Reference (720x1280): caja roja x142-332 y1074-1148 (196,30,41); verde x404-581 (39,156,75); flecha x345-395.
Salida: .mov ProRes 4444 con alfa, estatico durante --dur segundos (como el original).

  python herramientas/video/rotulo_antes_despues_mov.py --izq "AGRANDADA|INFLAMADA" --der "REDUCIDA|NORMAL" --dur 6 --ancho 1080 --alto 1920 --salida V791_rotulo_hook.mov
  --png solo escribe el PNG de prueba. Coste: CPU, 0 $."""
import argparse, subprocess, pathlib
from PIL import Image, ImageDraw, ImageFont
ap = argparse.ArgumentParser()
ap.add_argument('--izq', default='AGRANDADA|INFLAMADA'); ap.add_argument('--der', default='REDUCIDA|NORMAL')
ap.add_argument('--dur', type=float, default=6.0); ap.add_argument('--fps', type=int, default=24)
ap.add_argument('--ancho', type=int, default=1080); ap.add_argument('--alto', type=int, default=1920)
ap.add_argument('--salida', required=True); ap.add_argument('--png', action='store_true')
a = ap.parse_args()
K = a.ancho / 720.0
SS = 4  # supermuestreo
W, H = a.ancho * SS, a.alto * SS
im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
F = ImageFont.truetype('C:/Windows/Fonts/ArchivoNarrow-Bold.ttf', round(36 * K * SS))
def caja(x0, x1, col, txt):
    box = [x0 * K * SS, 1074 * K * SS, x1 * K * SS, 1148 * K * SS]
    d.rounded_rectangle(box, radius=9 * K * SS, fill=col, outline=(255, 255, 255, 255), width=max(2, round(1.6 * K * SS)))
    l1, l2 = txt.split('|'); cx = (x0 + x1) / 2 * K * SS
    for ln, cy in ((l1, 1093), (l2, 1129)):
        d.text((cx, cy * K * SS), ln, font=F, fill=(255, 255, 255, 255), anchor='mm')
caja(142, 332, (196, 30, 41, 255), a.izq)
caja(404, 581, (39, 156, 75, 255), a.der)
# flecha
y = 1111 * K * SS; x0 = 347 * K * SS; x1 = 396 * K * SS; hh = 8 * K * SS; hx = 376 * K * SS; ah = 17 * K * SS
d.polygon([(x0, y - hh / 2), (hx, y - hh / 2), (hx, y - ah), (x1, y), (hx, y + ah), (hx, y + hh / 2), (x0, y + hh / 2)], fill=(255, 255, 255, 255))
im = im.resize((a.ancho, a.alto), Image.LANCZOS)
png = pathlib.Path(a.salida).with_suffix('.png'); im.save(png)
if not a.png:
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-framerate', str(a.fps), '-i', str(png), '-t', str(a.dur), '-c:v', 'prores_ks',
                    '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', '-r', str(a.fps), a.salida], check=True)
print(a.salida)
