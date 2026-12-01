"""Hojas para FICHAR planos: 4 planos por hoja, 6 fotogramas por plano (de inicio a fin) con el timecode en la cabecera.
uso (desde la carpeta del proyecto): python hojas_fichas.py <video.mp4> <planos.json> [--fotogramas=6]
  planos.json = lista de {"n": 1, "inicio": "HH:MM:SS:FF", "fin": "HH:MM:SS:FF"}
Salida: <proyecto>/_salidas/referencia/hojas_fichas/hoja_<a>-<b>.png"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_comun"))
from pbb import salida, sec
from PIL import Image, ImageDraw, ImageFont

args = [a for a in sys.argv[1:] if not a.startswith("--")]
video, planos = args[:2]
N = int(next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--fotogramas=")), 6))
d = json.load(open(planos, encoding="utf-8"))
out = salida("referencia", "hojas_fichas")
W, H, per = 150, 267, 4
try:
    ft = ImageFont.truetype("arialbd.ttf", 15)
except OSError:
    ft = ImageFont.load_default()
tmp = out / "_t.jpg"
for p in range(0, len(d), per):
    ch = d[p:p + per]
    img = Image.new("RGB", (N * (W + 3), len(ch) * (H + 22)), "white")
    dr = ImageDraw.Draw(img)
    for r, c in enumerate(ch):
        a, b = sec(c["inicio"]), sec(c["fin"])
        dur = b - a
        y = r * (H + 22)
        dr.text((3, y + 2), f"CLIP {c['n']}  {c['inicio']} -> {c['fin']}  dur {dur:.2f}s", fill="black", font=ft)
        for k in range(N):
            t = a + 0.04 + (dur - 0.1) * k / (N - 1)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-vf", f"scale={W}:{H}", str(tmp)], check=True)
            img.paste(Image.open(tmp), (k * (W + 3), y + 20))
    img.save(out / f"hoja_{ch[0]['n']}-{ch[-1]['n']}.png")
tmp.unlink(missing_ok=True)
print("hojas en", out)
