"""Referencia - comprueba si los cortes que hay DENTRO del fichero de referencia coinciden con los cortes que
dice el director (su mapa de tomas), y si algún clip suyo contiene dos planos del original.

Dos cosas distintas que se confunden: los cortes de la secuencia de Premiere y los cortes que ya trae el video
compilado de la competencia. Este script lee el fichero frame a frame y mide el cambio de color (HSV) entre
frames consecutivos: los cortes duros disparan 0,20-0,30; un cambio de la caja de subtitulo o un gesto grande
dispara 0,10-0,16. Eso es lo que infla un detector automatico de planos (en V28 dio 3 cortes falsos: los
cambios de subtitulo dentro de tres selfies).

Uso (desde el proyecto, con el mapa de cortes en cortes_premiere.json y el video en REF/):
    python <repo>\\herramientas\\referencia\\cortes_internos.py [umbral=0.10]
    python <repo>\\herramientas\\referencia\\cortes_internos.py --video REF/V28_Reference.mp4 --cortes cortes_premiere.json
    python <repo>\\herramientas\\referencia\\cortes_internos.py --top 40          # solo la tabla de cambios

`cortes_premiere.json` puede ser {"inicios": [...], "fin": ...} o una lista de {"ini","fin"} / {"t":...}.
Sale por consola: los top cambios, cada corte detectado con su fuerza y si es un corte del director o un corte
interno del original, y por cada toma los cortes internos que caen dentro. Escribe `_mesa_local/cortes_internos.json`
y `_mesa_local/tira_cortes_internos.jpg` (un fotograma antes y otro despues de cada corte). Requiere opencv + Pillow.
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import json
import pathlib

import cv2
import numpy as np
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("--video", default="REF/V28_Reference.mp4")
ap.add_argument("--cortes", default="cortes_premiere.json")
ap.add_argument("umbral", nargs="?", type=float, default=0.10)
ap.add_argument("--tol", type=float, default=0.30, help="se considera el mismo corte del director si esta a menos de esto")
ap.add_argument("--top", type=int, default=30, help="cuantos cambios frame a frame imprimir")
ap.add_argument("--out-json", default="_mesa_local/cortes_internos.json")
ap.add_argument("--out-tira", default="_mesa_local/tira_cortes_internos.jpg")
ap.add_argument("--sin-tira", action="store_true")
a = ap.parse_args()

VIDEO = pathlib.Path(a.video)
if not VIDEO.exists():
    raise SystemExit("no existe el video %s" % VIDEO)
raw = json.loads(pathlib.Path(a.cortes).read_text(encoding="utf-8"))
ini = raw["inicios"] if isinstance(raw, dict) else [c.get("ini", c.get("t")) for c in raw]
fin = raw.get("fin") if isinstance(raw, dict) else None
CORTES = [{"ini": v, "fin": (ini[i + 1] if i + 1 < len(ini) else fin)} for i, v in enumerate(ini)]


def en_toma(tt):
    for i, c in enumerate(CORTES, 1):
        if c["ini"] - 1e-6 <= tt < (c["fin"] or 1e9) - 1e-6:
            return i
    return None


def sig(fr):
    s = cv2.resize(fr, (160, 285))
    return cv2.cvtColor(s, cv2.COLOR_BGR2HSV).astype(np.float32) / 255.0


cap = cv2.VideoCapture(str(VIDEO))
fps = cap.get(cv2.CAP_PROP_FPS)
prev, t, diffs, times = None, 0.0, [], []
while True:
    ok, fr = cap.read()
    if not ok:
        break
    cur = sig(fr)
    if prev is not None:
        diffs.append(float(np.abs(cur - prev).mean()))
        times.append(t + 1.0 / fps)
    prev = cur
    t += 1.0 / fps
cap.release()
diffs = np.array(diffs)
order = np.argsort(diffs)[::-1]

print("video %s | fps %.3f | frames leidos %d" % (VIDEO, fps, len(diffs)))
print("top %d cambios frame a frame (los cortes duros van muy por encima de los cambios de subtitulo):" % a.top)
for i in order[:a.top]:
    print("   t=%7.3f diff=%.3f toma=%s" % (times[i], diffs[i], en_toma(times[i])))

cands = []
for i in order:
    if diffs[i] < a.umbral:
        break
    tt = times[i]
    if any(abs(tt - c["t"]) < 1.0 for c in cands):
        continue
    cerca = min(range(1, len(CORTES) + 1), key=lambda k: abs(CORTES[k - 1]["ini"] - tt))
    delta = abs(CORTES[cerca - 1]["ini"] - tt)
    cands.append({"t": round(tt, 3), "fuerza": round(float(diffs[i]), 4),
                  "es_corte_del_director": bool(delta <= a.tol), "esta_en_la_toma": en_toma(tt)})
cands.sort(key=lambda x: x["t"])

print("\ncortes detectados dentro del fichero: %d" % len(cands))
for c in cands:
    print("  t=%7.3f fuerza=%.3f  %-28s toma=%s" % (
        c["t"], c["fuerza"], "ES CORTE DEL DIRECTOR" if c["es_corte_del_director"] else "corte interno del original",
        c["esta_en_la_toma"]))

print("\nmapa del director, con los cortes internos que caen dentro de cada toma:")
internos = {}
for i, c in enumerate(CORTES, 1):
    dentro = [x["t"] for x in cands if not x["es_corte_del_director"] and c["ini"] + a.tol < x["t"] < (c["fin"] or 1e9) - a.tol]
    internos[str(i)] = dentro
    print("  T%02d %7.3f-%7.3f  internos: %s" % (i, c["ini"], c["fin"] or -1, dentro or "-"))
coinc = sorted({x["esta_en_la_toma"] for x in cands if x["es_corte_del_director"]})
print("\nlos cortes del director que aparecen de verdad en el fichero: %s de %d (el primero es el inicio del video)"
      % (len(coinc), len(CORTES)))

pathlib.Path(a.out_json).parent.mkdir(parents=True, exist_ok=True)
with pathlib.Path(a.out_json).open("w", encoding="utf-8") as fh:
    json.dump({"video": str(VIDEO), "fps": fps, "umbral": a.umbral, "tol": a.tol,
               "cortes_detectados": cands, "coinciden_con_el_mapa": coinc, "internos_por_toma": internos},
              fh, ensure_ascii=False, indent=1)
print("json:", a.out_json)

if not a.sin_tira and cands:
    W, H, cols = 250, 444, 4
    n = len(cands) * 2
    rows = (n + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (W + 6) + 6, rows * (H + 22) + 6), (14, 14, 14))
    dr = ImageDraw.Draw(sheet)
    cap = cv2.VideoCapture(str(VIDEO))
    for k, c in enumerate(cands):
        for j, dt in enumerate((-0.4, 0.4)):
            cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int((c["t"] + dt) * fps)))
            ok, fr = cap.read()
            if not ok:
                continue
            im = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)).resize((W, H))
            pos = k * 2 + j
            x, y = 6 + (pos % cols) * (W + 6), 6 + (pos // cols) * (H + 22)
            sheet.paste(im, (x, y))
            dr.text((x + 4, y + H + 3), "T%02d %+.1fs t=%.2f" % (c["esta_en_la_toma"] or 0, dt, c["t"]),
                    fill=(255, 255, 0))
    cap.release()
    pathlib.Path(a.out_tira).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(a.out_tira, quality=90)
    print("tira:", a.out_tira)
