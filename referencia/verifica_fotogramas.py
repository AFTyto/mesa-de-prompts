"""Referencia - comprueba los fotogramas que ya elegiste como base de cada toma: que cada fichero sea de verdad
el tiempo que dice su `.json`, que este DENTRO de su corte, y que dos tomas distintas no esten usando el mismo
plano. Es el control que cierra la discusion "esto esta duplicado": se mide, no se opina.

Uso (desde el proyecto, con STILLS/inicios/T01.jpg... y _mesa_local/frames_11.json de fotogramas_estables.py):
    python <repo>\\herramientas\\referencia\\verifica_fotogramas.py --video REF/V28_Reference.mp4 \
        --cortes cortes_premiere.json --frames STILLS/inicios --json _mesa_local/frames_11.json --prefijo T
Sale por consola una tabla (toma | tiempo anotado | tiempo real del fichero | si cae dentro de su toma) y la
lista de parejas de tomas que se parecen. Escribe `_mesa_local/verificacion_frames.json` y una tira de tres
columnas por toma: el fichero | el video en el tiempo anotado | el video en el tiempo real. Requiere opencv + Pillow.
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
ap.add_argument("--video", required=True)
ap.add_argument("--cortes", default="cortes_premiere.json")
ap.add_argument("--frames", default="STILLS/inicios", help="carpeta con un fotograma por toma")
ap.add_argument("--json", dest="json", default="_mesa_local/frames_11.json", help="el .json de fotogramas_estables.py")
ap.add_argument("--prefijo", default="T", help="prefijo de los nombres: T01, T02...")
ap.add_argument("--ext", default=".jpg")
ap.add_argument("--numeros", nargs="*", type=int, help="limitar a estas tomas (por defecto todas las que hay)")
ap.add_argument("--pasos", type=float, default=0.5, help="rejon de busqueda del tiempo real, en segundos")
ap.add_argument("--pareja", type=float, default=0.10, help="por debajo de esta diferencia de color dos tomas se declaran parecidas")
ap.add_argument("--out-json", default="_mesa_local/verificacion_frames.json")
ap.add_argument("--out-tira", default="_mesa_local/tira_verificacion_frames.jpg")
ap.add_argument("--sin-tira", action="store_true")
a = ap.parse_args()

VIDEO = pathlib.Path(a.video)
if not VIDEO.exists():
    raise SystemExit("no existe el video %s" % VIDEO)
raw = json.loads(pathlib.Path(a.cortes).read_text(encoding="utf-8"))
ini = raw["inicios"] if isinstance(raw, dict) else [c.get("ini", c.get("t")) for c in raw]
fin = raw.get("fin") if isinstance(raw, dict) else None
CORTES = [{"ini": v, "fin": (ini[i + 1] if i + 1 < len(ini) else fin)} for i, v in enumerate(ini)]

# el .json de fotogramas_estables.py: acepta lista de {"plano","t"} o dict {"planos":[...]}
jf = json.loads(pathlib.Path(a.json).read_text(encoding="utf-8"))
lista = jf["planos"] if isinstance(jf, dict) and "planos" in jf else jf
ELEGIDO = {int(e["plano"]): e for e in lista}

cap = cv2.VideoCapture(str(VIDEO))
fps = cap.get(cv2.CAP_PROP_FPS)
print("video %s | fps %.3f | %d cortes en el mapa" % (VIDEO, fps, len(CORTES)))


def frame_at(t):
    cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(round(t * fps))))
    return cap.read()[1]


def sig(fr):
    s = cv2.resize(fr, (160, 285))
    return cv2.cvtColor(s, cv2.COLOR_BGR2HSV).astype(np.float32) / 255.0


nums = a.numeros or sorted(ELEGIDO) or list(range(1, len(CORTES) + 1))
filas, firmas, guardar = [], {}, []
for n in nums:
    nom = "%s%02d%s" % (a.prefijo, n, a.ext)
    p = pathlib.Path(a.frames) / nom
    if not p.exists():
        print("FALTA", p)
        continue
    img = cv2.imread(str(p))
    anotado = ELEGIDO.get(n, {}).get("t")
    dif_time = float(np.abs(sig(img) - sig(frame_at(anotado))).mean()) if anotado is not None else None
    dur = CORTES[n - 1]["fin"] if n <= len(CORTES) else len(CORTES)
    best, bestd = None, 9e9
    tt = 0.0
    while tt < CORTES[-1]["fin"]:
        f = frame_at(tt)
        d = float(np.abs(sig(img) - sig(f)).mean())
        if d < bestd:
            best, bestd = tt, d
        tt += a.pasos
    c = CORTES[n - 1]
    dentro = bool(best is not None and c["ini"] - 0.2 <= best < (c["fin"] or 1e9) + 0.2)
    filas.append({"toma": nom, "t_anotado": anotado, "t_real": round(best, 3), "diff": round(bestd, 4),
                  "diff_con_t_anotado": None if dif_time is None else round(dif_time, 4), "dentro_de_su_toma": dentro,
                  "su_toma": "%.3f-%.3f" % (c["ini"], c["fin"] or -1)})
    firmas[n] = sig(img)

print("\n%-8s %-11s %-9s %-8s %-9s %s" % ("toma", "t anotado", "t real", "diff", "dif_t anot", "dentro de su toma"))
for f in filas:
    print("%-8s %-11s %-9.2f %-8.3f %-9s %s" % (f["toma"], f["t_anotado"], f["t_real"] or 0, f["diff"],
                                                 "-" if f["diff_con_t_anotado"] is None else "%.3f" % f["diff_con_t_anotado"],
                                                 "SI" if f["dentro_de_su_toma"] else "*** FUERA ***"))
malas = [f["toma"] for f in filas if not f["dentro_de_su_toma"]]
print("\ntomas cuyo fichero NO esta dentro de su corte: %s" % (malas or "ninguna"))

parejas = []
for i in sorted(firmas):
    for j in sorted(firmas):
        if j <= i:
            continue
        d = float(np.abs(firmas[i] - firmas[j]).mean())
        if d < a.pareja:
            parejas.append({"a": i, "b": j, "diff": round(d, 4), "mismo_plano": bool(d < 0.05)})
print("parejas de tomas que se parecen (misma escena / mismo plano):")
for p in parejas:
    print("   %s%02d - %s%02d  diff=%.3f  %s" % (a.prefijo, p["a"], a.prefijo, p["b"], p["diff"],
                                                  "MISMO PLANO" if p["mismo_plano"] else "muy parecido"))
if not parejas:
    print("   ninguna por debajo de %.2f" % a.pareja)

pathlib.Path(a.out_json).parent.mkdir(parents=True, exist_ok=True)
with pathlib.Path(a.out_json).open("w", encoding="utf-8") as fh:
    json.dump({"video": str(VIDEO), "fps": fps, "verificacion": filas, "parejas_parecidas": parejas,
               "fuera_de_su_toma": malas}, fh, ensure_ascii=False, indent=1)
print("json:", a.out_json)

if not a.sin_tira and filas:
    W, H, cols = 210, 373, 3
    sheet = Image.new("RGB", (cols * (W + 6) + 6, len(filas) * (H + 22) + 6), (14, 14, 14))
    dr = ImageDraw.Draw(sheet)
    for i, f in enumerate(filas):
        imgs = [cv2.imread(str(pathlib.Path(a.frames) / f["toma"]))]
        if f["t_anotado"] is not None:
            imgs.append(frame_at(f["t_anotado"]))
        imgs.append(frame_at(f["t_real"]))
        for j, im in enumerate(imgs):
            if im is None:
                continue
            pil = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)).resize((W, H))
            x, y = 6 + j * (W + 6), 6 + i * (H + 22)
            sheet.paste(pil, (x, y))
            dr.text((x + 4, y + H + 3), "%s | fichero | video t=%s | video t=%.2f"
                    % (f["toma"], f["t_anotado"], f["t_real"] or 0), fill=(255, 255, 0))
    cap.release()
    pathlib.Path(a.out_tira).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(a.out_tira, quality=90)
    print("tira:", a.out_tira)
