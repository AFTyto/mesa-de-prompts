"""Hojas de contacto para VERIFICAR cortes de una referencia: por cada candidato, el fotograma justo antes y justo despues.
uso (desde la carpeta del proyecto): python hojas_cortes.py <video.mp4> <cortes.json> [--por-hoja=24]
  cortes.json = {"fps": 24, "candidatos": [segundos, ...]} (la salida de skills/drama-ad-machine/scripts/detectar_cortes.py)
Salida: <proyecto>/_salidas/referencia/hojas_cortes/hoja_NN.png (cada pareja lleva su numero y su segundo)"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_comun"))
from pbb import salida
from PIL import Image, ImageDraw

args = [a for a in sys.argv[1:] if not a.startswith("--")]
video, cortes = args[:2]
per = int(next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--por-hoja=")), 24))
d = json.load(open(cortes, encoding="utf-8"))
fps = d["fps"]
c = d["candidatos"]
out = salida("referencia", "hojas_cortes")
W, H, cols = 150, 266, 6


def fr(t, f):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", video, "-frames:v", "1", "-vf", f"scale={W}:-2", str(f)], check=True)


for s in range(0, len(c), per):
    ch = c[s:s + per]
    rows = (len(ch) + cols - 1) // cols
    img = Image.new("RGB", (cols * (2 * W + 10), rows * (H + 16)), "white")
    dr = ImageDraw.Draw(img)
    for k, t in enumerate(ch):
        i = s + k
        a, b = out / f"a{i}.jpg", out / f"b{i}.jpg"
        fr(t - 2 / fps, a)
        fr(t + 1 / fps, b)
        x = (k % cols) * (2 * W + 10)
        y = (k // cols) * (H + 16)
        img.paste(Image.open(a), (x, y + 14))
        img.paste(Image.open(b), (x + W, y + 14))
        dr.text((x + 2, y + 1), f"#{i} {t:.2f}s", fill="red")
    img.save(out / f"hoja_{s // per + 1:02d}.png")
print("hojas en", out)
