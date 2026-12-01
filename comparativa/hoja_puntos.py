"""Hoja de contactos de una comparativa side by side en INSTANTES CONCRETOS del video final (en vez de repartidos por igual).
uso (desde la raiz del repo): python herramientas/comparativa/hoja_puntos.py <carpeta_comparativa> <V> <t1,t2,...> [--cols=3]
Los tiempos son segundos del video FINAL; se buscan en el manifest y se extrae ese fotograma del video unido (lado izq = original, der = final).
Salida: <carpeta>/<V>_puntos.png."""
import json
import subprocess
import sys
from pathlib import Path

carp, V = Path(sys.argv[1]), sys.argv[2]
tiempos = [float(x) for x in sys.argv[3].split(",")]
COLS = next((int(a.split("=", 1)[1]) for a in sys.argv if a.startswith("--cols=")), 3)
SAL = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--salida=")), f"{V}_puntos.png")
cl = json.loads((carp / f"{V}_manifest.json").read_text(encoding="utf-8"))["clips"]
acum, pos = 0.0, []
for c in cl:
    pos.append(acum)
    acum += max(c["ref_dur"], c["fin_dur"], 0.2)
tmp = carp / "_puntos"
tmp.mkdir(exist_ok=True)
ficheros = []
for i, t in enumerate(tiempos):
    lado = "ref" if "--lado=ref" in sys.argv else "fin"  # --lado=ref: los tiempos son del ORIGINAL en vez del final
    k = next((j for j, c in enumerate(cl) if c[lado][0] <= t < c[lado][1]), None)
    if k is None:
        print("sin clip para", t)
        continue
    off = pos[k] + (t - cl[k][lado][0])
    f = tmp / f"p{i:02d}.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{off:.3f}", "-i", str(carp / f"{V}_comparacion.mp4"), "-frames:v", "1", "-vf", "scale=540:-2", str(f)], check=True)
    ficheros.append(f)
filas = -(-len(ficheros) // COLS)
cmd = ["ffmpeg", "-y", "-v", "error"]
for f in ficheros:
    cmd += ["-i", str(f)]
cmd += ["-filter_complex", "".join(f"[{i}:v]" for i in range(len(ficheros))) + f"xstack=inputs={len(ficheros)}:layout=" + "|".join(f"{(i % COLS) * 540}_{(i // COLS) * 510}" for i in range(len(ficheros))), str(carp / SAL)]
subprocess.run(cmd, check=True)
print(len(ficheros), "fotogramas ->", carp / SAL)
