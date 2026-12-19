"""Control de los SWAPS DE PERSONAJE de una tanda de tomas: cara por cara, contra el retrato asignado.

Que comprueba, con los mismos umbrales del censo del reparto (YuNet + SFace, modo cosine):
  (a) IDENTIDAD: la cara que ha salido tiene que parecerse al retrato MUCHO mas de lo que se parecia la del
      original. Umbral oficial 0,3636; por encima de 0,49 se considera la misma persona.
  (b) ENCUADRE: posicion y tamano de cada cara contra su fotograma base (la persona no se mueve).
  (c) CENSO: mismo numero de personas antes y despues.

Lee las tarjetas de la mesa del proyecto (_mesa_local/items), que son las que llevan el retrato en sus refs:
por eso el guion de tomas y la identidad salen de la mesa, no de una lista a mano.

Uso (desde el directorio del proyecto, p. ej. trabajo/videos/cayenne/V28/):
    python ../../../../herramientas/identidad/control_swap.py --tarjetas "S_T*" --v 1
    python .../control_swap.py --otros T07=2          # una toma con version distinta
    python .../control_swap.py --sin-tira              # solo numeros

Opciones: --tarjetas (glob de _mesa_local/items, por defecto "S_T*"), --v, --otros T07=2,
--swap-dir, --swap-patron "{t}_swap_v{v}.png", --base-dir, --base-patron "{t}_limpio_{v}.png", --base v3,
--retrato-patron "res/" (prefijo de la ref que es el retrato), --sin-tira, --json, --tira.

Salida: consola con la tabla y los FLAG, <json> (por defecto _mesa_local/control_swap.json) y la tira
limpio | swap (<tira>, por defecto _mesa_local/tira_swap.jpg). Los numeros no sustituyen mirarlo: para ver
las caras, identidad.py.
"""
import argparse
import json
import pathlib
import sys

import cv2
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "referencia"))
from censo_identidades import CONFIADO, OFICIAL, caras as caras_de  # noqa: E402
from censo_identidades import detector, modelo, sim, vector  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--tarjetas", default="S_T*")
ap.add_argument("--v", type=int, default=1)
ap.add_argument("--otros", nargs="*", default=[], help="version distinta para una toma: T07=2")
ap.add_argument("--swap-dir", default="TOMAS/SWAP")
ap.add_argument("--swap-patron", default="{t}_swap_v{v}.png")
ap.add_argument("--base-dir", default="TOMAS/LIMPIOS")
ap.add_argument("--base-patron", default="{t}_limpio_{v}.png")
ap.add_argument("--base", default="v3")
ap.add_argument("--retrato-patron", default="res/")
ap.add_argument("--sin-tira", action="store_true")
ap.add_argument("--json", default="_mesa_local/control_swap.json")
ap.add_argument("--tira", default="_mesa_local/tira_swap.jpg")
a = ap.parse_args()

W, H = 720, 1280
det = detector()
rec = cv2.FaceRecognizerSF.create(modelo("sface"), "")   # OpenCV 5: se alinea con alignCrop, no hay setAlignMode
OTROS = {k: int(v) for k, v in (x.split("=") for x in a.otros)}


def load(p):
    for base in ("", "_mesa_local/media/"):
        q = pathlib.Path(base) / str(p)
        if q.is_file():
            im = cv2.imread(str(q))
            if im is not None:
                return cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
    return None


def caras(im):
    return [{"x": f[0] / W, "y": f[1] / H, "w": f[2] / W, "h": f[3] / H, "px": f[:4], "conf": f[-1]}
            for f in caras_de(det, im)]


rows, paneles = [], []
print("umbrales SFace: oficial %.4f | misma persona por encima de %.2f" % (OFICIAL, CONFIADO))
print("%-5s %-22s %-6s %-6s %-7s %-7s %-7s %s" % (
    "toma", "retrato", "antes", "desp", "dx", "dy", "dw", "sim original -> sim swap  (contra el retrato)"))
for f in sorted(pathlib.Path("_mesa_local/items").glob(a.tarjetas + ".json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    t = f.stem.split("_", 1)[-1]
    ver = OTROS.get(t, a.v)
    swap = pathlib.Path(a.swap_dir) / a.swap_patron.format(t=t, v=ver)
    if not swap.exists():
        rows.append({"t": t, "error": "sin resultado"})
        print("%-5s (sin resultado)" % t)
        continue
    retr = [r["path"] for r in d.get("refs", []) if r.get("path", "").startswith(a.retrato_patron)]
    ib = load(pathlib.Path(a.base_dir) / a.base_patron.format(t=t, v=a.base))
    iS = load(swap)
    if ib is None or iS is None:
        rows.append({"t": t, "error": "no lee la base o el resultado"})
        print("%-5s (no leo el material)" % t)
        continue
    cB, cS = caras(ib), caras(iS)
    fr_all = []
    for r in retr:
        pim = load(r)
        pc = caras(pim) if pim is not None else []
        if pc:
            fr_all.append((r, vector(rec, pim, pc[0]["px"])))
        else:
            print("   AVISO %s: no detecta cara en el retrato %s" % (t, r))
    sims, deltas = [], []
    for c in cS:
        par = min(cB, key=lambda k: abs(k["x"] - c["x"]) + abs(k["y"] - c["y"])) if cB else None
        mejor = None
        for nom, fv in fr_all:
            s = sim(rec, vector(rec, iS, c["px"]), fv)
            if s is not None and (mejor is None or s > mejor[1]):
                mejor = (nom, s)
        sims.append((mejor[1] if mejor else None,
                     max([sim(rec, vector(rec, ib, par["px"]), fv) for _, fv in fr_all] or [None]) if par else None,
                     mejor[0] if mejor else None))
        if par:
            deltas.append((c["x"] - par["x"], c["y"] - par["y"], c["w"] - par["w"]))
    dx, dy, dw = deltas[0] if deltas else (0.0, 0.0, 0.0)
    bad = [i for i, (s, _, _) in enumerate(sims) if s is None or s < CONFIADO]
    mov = [i for i, (ddx, ddy, ddw) in enumerate(deltas) if abs(ddx) > 0.02 or abs(ddy) > 0.02 or abs(ddw) > 0.04]
    fmt = lambda v: "  -  " if v is None else "%.3f" % v
    detalle = "  ".join("%s -> %s (%s)%s" % (fmt(o), fmt(s), pathlib.Path(nm).stem if nm else "-",
                                             " ***NO SE RECONOCE***" if (s is None or s < CONFIADO) else "")
                       for s, o, nm in sims)
    rows.append({"t": t, "retrato": retr[0] if retr else None, "caras_antes": len(cB), "caras_despues": len(cS),
                 "retrato_sin_cara": bool(retr) and not fr_all,
                 "sim_original": [None if o is None else float(round(o, 4)) for _, o, _ in sims],
                 "sim_swap": [None if s is None else float(round(s, 4)) for s, _, _ in sims],
                 "mejor_retrato": [pathlib.Path(nm).stem if nm else None for _, _, nm in sims],
                 "deltas": [[float(round(v, 4)) for v in dd] for dd in deltas],
                 "flag": "; ".join(["cara %d no coincide" % i for i in bad] + ["cara %d movida" % i for i in mov])})
    print("%-5s %-22s %-6d %-6d %-7.3f %-7.3f %-7.3f %s" % (
        t, pathlib.Path(retr[0]).name if retr else "-", len(cB), len(cS), dx, dy, dw, detalle or "-"))
    paneles.append((t, ib, iS))

pathlib.Path(a.json).parent.mkdir(parents=True, exist_ok=True)
with pathlib.Path(a.json).open("w", encoding="utf-8") as fh:
    json.dump(rows, fh, ensure_ascii=False, indent=1)
print("\ncon la identidad correcta:", sum(1 for r in rows if "flag" in r and not r["flag"]), "de", len(rows))
for r in rows:
    if r.get("flag"):
        print("  FLAG", r["t"], r["flag"])

if paneles and not a.sin_tira:
    cw, ch = 250, 444
    sheet = Image.new("RGB", (2 * (cw + 8) + 12, len(paneles) * (ch + 24) + 12), (10, 10, 10))
    dr = ImageDraw.Draw(sheet)
    for i, (t, im1, im2) in enumerate(paneles):
        for j, im in enumerate((im1, im2)):
            pil = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB)).resize((cw, ch))
            x, y = 6 + j * (cw + 8), 6 + i * (ch + 24)
            sheet.paste(pil, (x, y))
            if j == 0:
                dr.text((6, y + ch + 5), "%s   base %s | resultado v%d" % (t, a.base, a.v), fill=(255, 255, 0))
    pathlib.Path(a.tira).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(a.tira, quality=90)
    print("tira:", a.tira)
