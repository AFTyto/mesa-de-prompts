r"""REFERENCIA - ELIGE EL FOTOGRAMA ESTABLE de cada plano (nunca el de la transicion).

Para cada corte del original mide varios candidatos repartidos por el plano y se queda con el frame
asentado: el que tiene la cara mejor detectada y mas grande, desempatando por nitidez (un barrido de
corte baja la cara y sube los bordes). Sirve para sacar la base sobre la que se limpia un plano o se
hace un swap, sin caer en el fotograma del fundido.

Uso (desde la carpeta del proyecto):
    python <repo>/herramientas/referencia/fotogramas_estables.py --video REF/V28_Reference.mp4 --cortes cortes_premiere.json
    python .../fotogramas_estables.py [--solo 5 13] [--fracs 0.18 0.30 0.45 0.60 0.75]
                                      [--out STILLS/base_raw] [--candidatos STILLS/candidatos]
                                      [--json _mesa_local/frames_elegidos.json] [--tira _mesa_local/tira_frames_elegidos.jpg]
                                      [--por-hoja 4]

Dos posturas:
  SIN flag            elige el mejor fotograma del plano (el del centro, el mas asentado). Vale para
                      mirar identidades y hacer un swap donde solo importa la composicion.
  --preferir-inicio   elige el PRIMER fotograma asentado del plano (dentro de --ventana-inicio, y solo
                      si llega al --ratio de la mejor puntuacion). Es el que se usa cuando la toma se va
                      a animar desde el primer fotograma del corte: el swap y el primer frame son el mismo.
  --tira-composicion <jpg>   hoja con el fotograma al 10 / 50 / 90 % de cada plano y su numero de caras:
                      se ve si ENTRA ALGUIEN dentro del plano (y por tanto la toma necesita la receta de
                      Omni de entrada a mitad). Cada plano elegido lleva ademas
                      entra_alguien_dentro_del_plano en el .json.

Salida:
  <out>/T<nn>.png                 el fotograma elegido (con sus rotulos quemados: es el que se limpia despues)
  <candidatos>/T<nn>_<t>.png      los candidatos mirados
  <json>                          por plano: el tiempo elegido, a cuanto del inicio del plano, caras, nitidez y todos los candidatos
  <tira>.jpg                      hoja de contacto para que el director lo revise de un vistazo

Necesita OpenCV (opencv-python) y Pillow. Los modelos de cara (YuNet) se bajan solos a
referencia/modelos/ la primera vez. CPU: 17 planos de 61 s, ~40 s.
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
import shutil
import subprocess
import urllib.request

import cv2
import numpy as np
from PIL import Image, ImageDraw

MODELOS = pathlib.Path(__file__).resolve().parent / "modelos"
_YUNET = ("face_detection_yunet_2023mar.onnx",
          "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx")


def modelo_yunet():
    """Ruta del YuNet; lo descarga una vez en referencia/modelos/ si no esta."""
    MODELOS.mkdir(parents=True, exist_ok=True)
    p = MODELOS / _YUNET[0]
    if not p.exists():
        print("descargando", _YUNET[0], "->", p)
        urllib.request.urlretrieve(_YUNET[1], p)
    return str(p)


def nitidez(img):
    return float(cv2.Laplacian(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--cortes", default="cortes_premiere.json")
    ap.add_argument("--solo", nargs="*", type=int)
    ap.add_argument("--fracs", nargs="*", type=float,
                    default=[0.05, 0.10, 0.18, 0.30, 0.50, 0.72])
    ap.add_argument("--preferir-inicio", action="store_true",
                    help="el frame elegido es el primero asentado del plano (para animar desde el primer "
                         "fotograma del corte), no el mejor del centro: gana el candidato mas antiguo cuyo "
                         "score llega al --ratio (0.92 del mejor).")
    ap.add_argument("--ratio", type=float, default=0.92)
    ap.add_argument("--ventana-inicio", type=float, default=0.35)
    ap.add_argument("--tira-composicion", default="",
                    help="ruta de una hoja que pone, por plano, el fotograma al 10 / 50 / 90 % con su numero "
                         "de caras: sirve para ver si ENTRA ALGUIEN dentro del plano.")
    ap.add_argument("--out", default="STILLS/base_raw")
    ap.add_argument("--candidatos", default="STILLS/candidatos")
    ap.add_argument("--json", default="_mesa_local/frames_elegidos.json")
    ap.add_argument("--tira", default="_mesa_local/tira_frames_elegidos.jpg")
    ap.add_argument("--por-hoja", type=int, default=4)
    ap.add_argument("--ancho", type=int, default=250)
    a = ap.parse_args()

    cortes = json.loads(pathlib.Path(a.cortes).read_text(encoding="utf-8"))
    ini = cortes["inicios"]
    fin = cortes.get("fin")
    planos = a.solo or list(range(1, len(ini) + 1))

    det = cv2.FaceDetectorYN.create(modelo_yunet(), "", (320, 320), 0.5, 0.3, 20)
    pathlib.Path(a.out).mkdir(parents=True, exist_ok=True)
    pathlib.Path(a.candidatos).mkdir(parents=True, exist_ok=True)

    elegidos = []
    for n in planos:
        t0 = ini[n - 1]
        t1 = ini[n] if n < len(ini) else (fin if fin else t0 + 1)
        dur = max(0.1, t1 - t0)
        fracs = a.fracs if dur > 1.5 else [0.25, 0.5, 0.75]
        cands, best = [], None
        for fr in fracs:
            t = round(t0 + dur * fr, 3)
            out = f"{a.candidatos}/T{n:02d}_{t:.3f}.png"
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                            "-ss", f"{t:.3f}", "-i", a.video, "-frames:v", "1", out], check=False)
            img = cv2.imread(out)
            if img is None:
                continue
            h, w = img.shape[:2]
            det.setInputSize((w, h))
            _, found = det.detect(img)
            found = [] if found is None else found
            ncar = len(found)
            conf = float(max([c[4] for c in found], default=0.0))
            area = float(max([(c[2] * c[3]) for c in found], default=0.0))
            nito = nitidez(img)
            score = ncar * 1000 + conf * 400 + area / 4000 + nito / 60
            row = {"t": t, "frac": fr, "dentro_del_plano_s": round(t - t0, 2), "caras": ncar,
                   "conf": round(conf, 3), "cara_px": int(area), "nitidez": round(nito, 1),
                   "score": round(score, 2), "img": out}
            cands.append(row)
            if best is None or score > best["score"]:
                best = row
        rows = [{k: v for k, v in r.items() if k != "img"} for r in cands]
        if best is None:
            elegidos.append({"plano": n, "error": "sin candidatos legibles", "candidatos": rows})
            print("  T%02d: SIN CANDIDATOS LEGIBLES" % n)
            continue
        if a.preferir_inicio:
            # Con --preferir-inicio solo compiten los candidatos de la ventana inicial: la base del swap
            # es el primer fotograma asentado DEL CORTE, que es tambien el primer frame de la toma.
            venv = [r for r in cands if r["frac"] <= a.ventana_inicio] or cands
            top = max(r["score"] for r in venv)
            best = min([r for r in venv if r["score"] >= a.ratio * top], key=lambda r: r["t"])
        mas_tarde = max([r["caras"] for r in cands if r["t"] > best["t"]], default=best["caras"])
        entra = mas_tarde > best["caras"]
        elegidos.append({"plano": n, "t": best["t"], "frac": best["frac"],
                        "dentro_del_plano": f"{best['t'] - t0:.2f} s de {dur:.2f} s",
                        "caras": best["caras"], "nitidez": round(best["nitidez"], 1),
                        "entra_alguien_dentro_del_plano": entra,
                        "caras_max_despues": mas_tarde, "candidatos": rows})
        print("  T%02d -> t=%.3f (%.2f s dentro del plano, %.0f%%) caras=%d nitidez=%.0f%s"
              % (n, best["t"], best["t"] - t0, 100 * best["frac"], best["caras"], best["nitidez"],
                 "  << ENTRA GENTE dentro del plano" if entra else ""))
        dst = f"{a.out}/T{n:02d}.png"
        shutil.copyfile(best["img"], dst)

    jp = pathlib.Path(a.json)
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(elegidos, ensure_ascii=False, indent=1), encoding="utf-8")

    W, H = a.ancho, int(a.ancho * 1920 / 1080)
    ok = [e for e in elegidos if "t" in e]
    cols = a.por_hoja
    sheet = Image.new("RGB", (50 + cols * (W + 10), (H + 10) * ((len(ok) + cols - 1) // cols) + 10), (16, 16, 16))
    dr = ImageDraw.Draw(sheet)
    for i, e in enumerate(ok):
        im = Image.open(f"{a.out}/T{e['plano']:02d}.png").convert("RGB")
        im.thumbnail((W, H))
        x, y = 10 + (i % cols) * (W + 10), 5 + (i // cols) * (H + 10)
        sheet.paste(im, (x, y))
        dr.text((x + 4, y + 4), f"T{e['plano']:02d} t={e['t']} caras={e['caras']}", fill=(255, 255, 0))
    tp = pathlib.Path(a.tira)
    tp.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(str(tp), quality=90)
    print(f"escrito {a.out}/ ({len(ok)} frames) + {a.json} + {a.tira}")

    if a.tira_composicion:
        # Que hay dentro de cada plano al 10 / 50 / 90 %: para ver si entra alguien, o si el
        # fotograma elegido no alcanza a la persona que aparece despues.
        Wc, Hc = 215, int(215 * 1920 / 1080)
        comp = pathlib.Path(a.candidatos) / "comp"
        comp.mkdir(parents=True, exist_ok=True)
        fracs3 = [0.10, 0.50, 0.90]
        sh2 = Image.new("RGB", (50 + 3 * (Wc + 10), (Hc + 10) * len(ok) + 10), (16, 16, 16))
        dr2 = ImageDraw.Draw(sh2)
        for i, e in enumerate(ok):
            n = e["plano"]
            t0 = ini[n - 1]
            t1 = ini[n] if n < len(ini) else (fin if fin else t0 + 1)
            dur = max(0.1, t1 - t0)
            for j, fr in enumerate(fracs3):
                t = round(t0 + dur * fr, 3)
                p = comp / ("T%02d_%02d%%.png" % (n, int(fr * 100)))
                subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                                "-ss", f"{t:.3f}", "-i", a.video, "-frames:v", "1", str(p)], check=False)
                img = cv2.imread(str(p))
                if img is None:
                    continue
                h, w = img.shape[:2]
                det.setInputSize((w, h))
                _, found = det.detect(img)
                ncar = 0 if found is None else len(found)
                im = Image.open(str(p)).convert("RGB")
                im.thumbnail((Wc, Hc))
                x, y = 10 + j * (Wc + 10), 5 + i * (Hc + 10)
                sh2.paste(im, (x, y))
                dr2.text((x + 4, y + 4), f"T{n:02d} {int(fr*100)}% {t:.2f}s caras={ncar}", fill=(255, 255, 0))
        q = pathlib.Path(a.tira_composicion)
        q.parent.mkdir(parents=True, exist_ok=True)
        sh2.save(str(q), quality=88)
        print("composicion por plano (10/50/90 %):", q)


if __name__ == "__main__":
    main()
