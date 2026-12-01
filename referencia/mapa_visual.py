"""Mapa de planos VISUAL: un fotograma por plano con su numero, timecode de entrada y duracion, en paginas de 8x5.
uso (desde la carpeta del proyecto): python mapa_visual.py <video.mp4> <planos.json>
  planos.json = lista de {"n": 1, "inicio": "00:00:00:00", "fin": "00:00:02:01"} (a 24 fps; sale de get_active_sequence de Premiere)
Salida: <proyecto>/_salidas/referencia/mapa_visual/MAPA_PLANOS_<pagina>_clips<a>-<b>.png"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_comun"))
from pbb import salida, sec
from PIL import Image, ImageDraw, ImageFont

video, planos = sys.argv[1:3]
d = json.load(open(planos, encoding="utf-8"))
out = salida("referencia", "mapa_visual")
W, H, cols, rows, lab = 160, 284, 8, 5, 34
per = cols * rows
try:
    ft, fs = ImageFont.truetype("arialbd.ttf", 14), ImageFont.truetype("arial.ttf", 12)
except OSError:
    ft = fs = ImageFont.load_default()
for p in range(0, len(d), per):
    ch = d[p:p + per]
    r = (len(ch) + cols - 1) // cols
    img = Image.new("RGB", (cols * (W + 6) + 6, r * (H + lab + 6) + 6), (30, 30, 30))
    dr = ImageDraw.Draw(img)
    for k, c in enumerate(ch):
        x = 6 + (k % cols) * (W + 6)
        y = 6 + (k // cols) * (H + lab + 6)
        f = out / f"t{c['n']}.jpg"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{sec(c['inicio']) + 0.08:.3f}", "-i", video, "-frames:v", "1", "-vf", f"scale={W}:{H}", str(f)], check=True)
        img.paste(Image.open(f), (x, y))
        dur = sec(c["fin"]) - sec(c["inicio"])
        dr.text((x + 2, y + H + 2), str(c["n"]), fill="white", font=ft)
        dr.text((x + 34, y + H + 3), c["inicio"], fill=(150, 230, 150), font=fs)
        dr.text((x + 2, y + H + 18), f"dur {dur:.1f}s", fill=(180, 180, 180), font=fs)
    img.save(out / f"MAPA_PLANOS_{p // per + 1}_clips{ch[0]['n']}-{ch[-1]['n']}.png")
print("paginas en", out)
