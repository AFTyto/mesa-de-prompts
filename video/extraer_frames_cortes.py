"""Extrae fotogramas (inicio, medio, fin) de cada corte de un video y monta hojas de contacto numeradas.

Uso (rutas absolutas, no toca trabajo/):
  python herramientas/video/extraer_frames_cortes.py <video> <cortes.json> <carpeta_salida> [--por-hoja 8] [--ancho 360]

cortes.json = lista de {"corte": 1, "ini": 0.0, "fin": 1.56}  (segundos de la secuencia de Premiere).
Salida: <salida>/C##_ini.png, C##_med.png, C##_fin.png y <salida>/hojas/hoja_##.jpg (frame medio de cada corte, con su C## y tiempos).
"""
import json, subprocess, sys, pathlib, argparse
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("cortes"); ap.add_argument("salida")
ap.add_argument("--por-hoja", type=int, default=8); ap.add_argument("--ancho", type=int, default=360)
a = ap.parse_args()
out = pathlib.Path(a.salida); (out / "hojas").mkdir(parents=True, exist_ok=True)
cortes = json.loads(pathlib.Path(a.cortes).read_text(encoding="utf-8"))

def frame(t, dest):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", a.video, "-frames:v", "1", str(dest)], check=True)

for c in cortes:
    n = c["corte"]; d = c["fin"] - c["ini"]
    for nom, t in (("ini", c["ini"] + 0.06), ("med", c["ini"] + d / 2), ("fin", c["fin"] - 0.08)):
        frame(max(0, t), out / f"C{n:02d}_{nom}.png")

font = ImageFont.load_default()
try: font = ImageFont.truetype("arial.ttf", 18)
except Exception: pass
for h in range(0, len(cortes), a.por_hoja):
    grupo = cortes[h:h + a.por_hoja]
    ims = []
    for c in grupo:
        im = Image.open(out / f"C{c['corte']:02d}_med.png").convert("RGB")
        w = a.ancho; im = im.resize((w, int(im.height * w / im.width)))
        ImageDraw.Draw(im).rectangle([0, 0, w, 26], fill=(0, 0, 0))
        ImageDraw.Draw(im).text((6, 3), f"C{c['corte']:02d}  {c['ini']:.2f}-{c['fin']:.2f}s", fill=(255, 255, 0), font=font)
        ims.append(im)
    hoja = Image.new("RGB", (a.ancho * len(ims), ims[0].height))
    for i, im in enumerate(ims): hoja.paste(im, (i * a.ancho, 0))
    hoja.save(out / "hojas" / f"hoja_{h // a.por_hoja + 1:02d}.jpg", quality=88)
print(len(cortes), "cortes ->", out)
