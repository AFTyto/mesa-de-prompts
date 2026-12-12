r"""Verifica un .mov de subtitulos (ProRes 4444 con alfa) contra los cortes de la secuencia: saca del CANAL ALFA del propio mov los fotogramas en que cambia el texto (entra, sale o pasa a otro cue)
y mide la distancia de cada cambio al corte mas cercano. No mira el texto: mira lo que de verdad se ve en el render.

Uso (desde la raiz del repo):
  python herramientas/video/verificar_subs_cortes.py <subs.mov> <cortes.json> [--fps 25] [--ventana 8]
cortes.json = lista de segundos de los cortes (los inicios de clip de la pista de video de la secuencia de Premiere).
Salida: cuantos cambios caen EXACTO en un corte, cuantos a 1-2/3-6 fotogramas, y la lista de los que quedan cerca pero no en el corte (para revisar)."""
import argparse
import json
import subprocess

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("mov")
ap.add_argument("cortes")
ap.add_argument("--fps", type=int, default=25)
ap.add_argument("--ventana", type=int, default=8)
a = ap.parse_args()

W, H = 135, 240
cmd = ["ffmpeg", "-v", "error", "-i", a.mov, "-vf", f"alphaextract,scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"]
raw = subprocess.run(cmd, capture_output=True).stdout
n = len(raw) // (W * H)
fr = np.frombuffer(raw[: n * W * H], dtype=np.uint8).reshape(n, H, W).astype(np.int16)
cortes = sorted({int(round(float(x) * a.fps)) for x in json.load(open(a.cortes))})
cambios = [i for i in range(1, n) if np.abs(fr[i] - fr[i - 1]).mean() > 0.15]
print(f"{n} fotogramas, {len(cortes)} cortes, {len(cambios)} cambios de texto")
cont = {"exacto": 0, "1-2": 0, "3-6": 0, "otro": 0}
dudosos = []
for c in cambios:
    v = min(cortes, key=lambda x: (abs(x - c), x))
    d = c - v
    if d == 0:
        cont["exacto"] += 1
    elif abs(d) <= 2:
        cont["1-2"] += 1
        dudosos.append((c, d))
    elif abs(d) <= 6:
        cont["3-6"] += 1
        dudosos.append((c, d))
    else:
        cont["otro"] += 1
print("distancia al corte mas cercano:", cont)
print("cambios a 1-6 fotogramas de un corte SIN estar en el (el sub cambia desfasado del corte):")
for c, d in dudosos:
    print(f"  f{c} ({c / a.fps:.2f}s) el texto cambia {d:+d} fot. respecto al corte")
# cortes que caen con texto en pantalla y sin cambio de texto en +-1: informativo
sin = [v for v in cortes if not any(abs(c - v) <= 1 for c in cambios)]
print(f"cortes sin cambio de texto (el cue sigue por encima del corte): {len(sin)} de {len(cortes)}")
