r"""REFERENCIA - CENSO DE PERSONAS de un original: cuanta gente hay en cada plano y quien es quien.

Dos modos, ambos midiendo (YuNet detecta las caras, SFace las compara):

1) CENSO (por defecto). Sobre un fotograma por plano: cuantas caras hay en cada plano (principal y
   secundarias, con su tamano en pixeles), matriz de similitud entre la cara principal de cada plano,
   y agrupacion con dos umbrales. Cierra el reparto antes de sembrar retratos o swaps.
   python <repo>/herramientas/referencia/censo_identidades.py --frames STILLS/base_raw --desde 1 --hasta 17 \
          [--json _mesa_local/censo.json] [--tira-primarias _mesa_local/tira_primarias.jpg] \
          [--tira-secundarias _mesa_local/tira_secundarias.jpg] [--umbral-estricto 0.50]

2) COMPARA (un grupo de planos, con TODOS sus frames candidatos). Responde «esta persona del plano X
   es la misma del plano Y?» con el max y la media sobre todas las parejas de caras de varios
   fotogramas, mas una tira grande para mirar.
   python .../censo_identidades.py --compara 5 6 8 15 16 [--candidatos STILLS/candidatos] \
          [--json _mesa_local/compara.json]

Escalones de SFace (OpenCV): 0,3636 es el umbral oficial de verificacion (FAR 1e-4). Por encima de
0,49 se lee como la misma persona con confianza. Entre 0,40 y 0,49 es dudoso: se decide MIRANDO la
tira y con mas fotogramas; el numero se reporta junto con la decision, nunca solo.

Una cara secundaria que coincide con la principal de otro plano NO es un personaje nuevo: puede ser la
misma persona captada desde otro angulo en el mismo plano (pas en V28: la cuarta cara del ascensor era
una segunda lectura de la cabeza del hombre). Comprueba en la tira de secundaria si en su propio plano ya
hay otra cara que coincide, y en ese caso no la cuentes.

Necesita opencv-python y Pillow. YuNet y SFace se descargan solos a referencia/modelos/ la primera vez
(~40 MB). CPU: 17 planos, ~60 s. Salida adicional: una tira con la cara principal de cada plano en orden
y otra con las secundarias de los planos con mas gente (para cerrar identidades a ojo).
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import itertools
import json
import pathlib
import urllib.request

import cv2
from PIL import Image, ImageDraw

MODELOS = pathlib.Path(__file__).resolve().parent / "modelos"
DL = {
    "yunet": ("face_detection_yunet_2023mar.onnx",
              "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"),
    "sface": ("face_recognition_sface_2021dec.onnx",
              "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx"),
}
OFICIAL, CONFIADO = 0.3636, 0.49


def modelo(clave):
    MODELOS.mkdir(parents=True, exist_ok=True)
    name, url = DL[clave]
    p = MODELOS / name
    if not p.exists():
        print("descargando", name)
        urllib.request.urlretrieve(url, p)
    return str(p)


def detector():
    return cv2.FaceDetectorYN.create(modelo("yunet"), "", (320, 320), 0.5, 0.3, 20)


def recogn():
    rec = cv2.FaceRecognizerSF.create(modelo("sface"), "")
    rec.setAlignMode(cv2.FaceRecognizerSF_ALIGN_MODE_BRIGHT)
    return rec


def caras(det, img):
    """Caras ordenadas por tamano: [x, y, w, h, conf], tamano en px."""
    h, w = img.shape[:2]
    det.setInputSize((w, h))
    _, found = det.detect(img)
    found = [] if found is None else list(found)
    found.sort(key=lambda f: -(f[2] * f[3]))
    return found


def vector(rec, img, f):
    return rec.feature(rec.alignCrop(img, f), cv2.FaceRecognizerSF_FR_COSINE)


def sim(rec, a, b):
    return float(rec.match(a, b, cv2.FaceRecognizerSF_FR_COSINE))


def crop(path, c):
    im = Image.open(path)
    x, y, w, h = (c["x"], c["y"], c["w"], c["h"]) if isinstance(c, dict) else c[:4]
    cx, cy, s = x + w / 2, y + h / 2, max(w, h) * 1.35
    box = (int(max(cx - s, 0)), int(max(cy - s, 0)), int(min(cx + s, im.width)), int(min(cy + s, im.height)))
    return im.convert("RGB").crop(box)


def planos(a):
    return list(range(a.desde, a.hasta + 1))


def frames_de(a, n):
    """Todos los frames disponibles de un plano: el elegido y sus candidatos."""
    out = []
    p = pathlib.Path(a.frames) / ("T%02d.png" % n)
    if p.exists():
        out.append(str(p))
    d = pathlib.Path(a.candidatos)
    if d.is_dir():
        out += sorted(str(q) for q in d.glob("T%02d_*.png" % n))
    return out


def modo_censo(a):
    det, rec = detector(), recogn()
    data = []
    for n in planos(a):
        p = pathlib.Path(a.frames) / ("T%02d.png" % n)
        if not p.exists():
            continue
        img = cv2.imread(str(p))
        cs = caras(det, img)
        feats = [vector(rec, img, f) for f in cs]
        data.append({"plano": n, "frame": str(p),
                     "caras": [{"x": int(c[0]), "y": int(c[1]), "w": int(c[2]), "h": int(c[3]),
                                "conf": round(float(c[4]), 3), "px": int(c[2] * c[3])} for c in cs],
                     "_f": feats})
        print("T%02d: %d caras %s" % (n, len(cs), [c["px"] for c in cs]))

    prim = {d["plano"]: d["_f"][0] for d in data if d["_f"]}
    keys = sorted(prim)
    matriz = {}
    for a1, b1 in itertools.combinations(keys, 2):
        matriz["%02d-%02d" % (a1, b1)] = round(sim(rec, prim[a1], prim[b1]), 3)
    print("\nmatriz de similitud (cara principal de cada plano):")
    for k in sorted(matriz, key=lambda k: -matriz[k]):
        if matriz[k] >= 0.30:
            print("  %-7s %.3f %s" % (k, matriz[k], "LA MISMA" if matriz[k] >= a.umbral_estricto
                                      else ("misma (oficial)" if matriz[k] >= CONFIADO else "dudoso" if matriz[k] >= 0.40 else "")))
    grupos = []
    for k, v in matriz.items():
        if v >= a.umbral_estricto:
            x, y = int(k[:2]), int(k[3:])
            for g in grupos:
                if x in g or y in g:
                    g.update((x, y))
                    break
            else:
                grupos.append({x, y})
    sueltas = [n for n in keys if not any(n in g for g in grupos)]
    print("\nagrupados con umbral estricto %s:" % a.umbral_estricto)
    for g in sorted(grupos, key=lambda g: -len(g)):
        print("  MISMA PERSONA en:", sorted(g))
    print("  identidades aparte:", sueltas)

    out = {"oficial": OFICIAL, "confiado": CONFIADO, "estricto": a.umbral_estricto,
           "planos": [{k: v for k, v in d.items() if k != "_f"} for d in data],
           "matriz_principales": matriz,
           "grupos": [sorted(g) for g in grupos], "aparte": sueltas}

    _tira(data, a.tira_primarias, 300, lambda d: 0 if d["caras"] else None)
    secund = [d for d in data if len(d["caras"]) > 1]
    if secund:
        _tira(secund, a.tira_secundarias, 300, lambda d: 1)
        print("una secundaria que coincide con la principal de otro plano: mirala en %s antes de "
              "anadirla al reparto (puede ser una segunda lectura de la misma persona)" % a.tira_secundarias)
    _write(a.json, out)


def _tira(data, destino, w, sel):
    tiles = []
    for d in data:
        i = sel(d)
        if i is None or i >= len(d["caras"]):
            continue
        tiles.append((d["plano"], crop(d["frame"], d["caras"][i]), d["caras"][i]))
    if not tiles:
        return
    th = int(w * 1.35)
    cols = min(6, len(tiles))
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (50 + cols * (w + 10), (th + 10) * rows + 10), (16, 16, 16))
    dr = ImageDraw.Draw(sheet)
    for i, (n, im, c) in enumerate(tiles):
        x, y = 10 + (i % cols) * (w + 10), 5 + (i // cols) * (th + 10)
        im.thumbnail((w, th))
        sheet.paste(im, (x, y))
        dr.text((x + 4, y + 4), "T%02d %dx%d conf%.2f" % (n, c["w"], c["h"], c["conf"]), fill=(255, 255, 0))
    p = pathlib.Path(destino)
    p.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(str(p), quality=90)
    print("tira:", p)


def modo_compara(a):
    det, rec = detector(), recogn()
    feats, frames = {}, {}
    for n in a.compara:
        for path in frames_de(a, n):
            img = cv2.imread(path)
            if img is None:
                continue
            cs = caras(det, img)
            feats.setdefault(n, []).extend([vector(rec, img, f) for f in cs[:4]])
            frames.setdefault(n, []).append((path, len(cs)))
        print("T%02d: %d frames, %d caras" % (n, len(frames.get(n, [])), len(feats.get(n, []))))
    pares = []
    for x, y in itertools.combinations(sorted(feats), 2):
        vals = [sim(rec, u, v) for u, v in itertools.product(feats[x], feats[y])]
        if not vals:
            continue
        pares.append({"par": "%02d-%02d" % (x, y), "n": len(vals), "max": round(max(vals), 3),
                      "media": round(sum(vals) / len(vals), 3),
                      "veredicto": "LA MISMA" if max(vals) >= a.umbral_estricto else
                                   ("misma (oficial)" if max(vals) >= CONFIADO else
                                    "dudoso, mira la tira" if max(vals) >= 0.40 else "DISTINTOS")})
    pares.sort(key=lambda p: -p["max"])
    print("\nmax y media sobre TODOS los frames candidatos:")
    for p in pares:
        print("  %-7s max %.3f media %.3f (%d parejas) -> %s" % (p["par"], p["max"], p["media"], p["n"], p["veredicto"]))
    _write(a.json, {"oficial": OFICIAL, "estricto": a.umbral_estricto,
                    "frames": frames, "pares": pares})

    W, H = 470, 830
    sheet = Image.new("RGB", (len(a.compara) * (W + 10) + 40, H + 40), (16, 16, 16))
    dr = ImageDraw.Draw(sheet)
    for j, n in enumerate(sorted(a.compara)):
        path = pathlib.Path(a.frames) / ("T%02d.png" % n)
        src = path if path.exists() else (frames.get(n) or [("",)])[0][0]
        if not src or not pathlib.Path(src).exists():
            continue
        im = Image.open(src).convert("RGB")
        im.thumbnail((W, H))
        x = 10 + j * (W + 10)
        sheet.paste(im, (x, 5))
        dr.text((x + 4, 9), "T%02d" % n, fill=(255, 255, 0))
    q = pathlib.Path(a.json).with_suffix(".jpg")
    sheet.save(str(q), quality=88)
    print("tira grande:", q)


def _write(dest, obj):
    p = pathlib.Path(dest)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    print("escrito", dest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="STILLS/base_raw")
    ap.add_argument("--candidatos", default="STILLS/candidatos")
    ap.add_argument("--desde", type=int, default=1)
    ap.add_argument("--hasta", type=int, default=99)
    ap.add_argument("--compara", nargs="*", type=int, help="modo COMPARA: lista de planos")
    ap.add_argument("--json", default="_mesa_local/censo_identidades.json")
    ap.add_argument("--tira-primarias", default="_mesa_local/tira_primarias.jpg")
    ap.add_argument("--tira-secundarias", default="_mesa_local/tira_secundarias.jpg")
    ap.add_argument("--umbral-estricto", type=float, default=0.50)
    a = ap.parse_args()
    if a.compara:
        modo_compara(a)
    else:
        modo_censo(a)


if __name__ == "__main__":
    main()
