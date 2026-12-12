r"""Mesa de prompts - reune en TOMAS/APROBADAS/T<nn>.png todas las imagenes finales de las tomas.

Fuentes, por toma:
  1. Manual: TOMAS/MANUAL/<T>/ el fichero cuyo nombre contiene _vfinal (gana siempre sobre la automatica).
  2. Automatica: el resultado con estado «aprobado» en la mesa (<mesa>/items/<id>.json) -> fichero local
     TOMAS/A/<T>_A_v<v>.png (o la ruta indicada con --patron).
Copia (nunca mueve), comprueba que la imagen es 9:16 y de al menos 1080 px de ancho (avisa si no), y escribe
TOMAS/APROBADAS/origen.json con la fuente de cada toma.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\reunir_aprobadas.py --mesa _mesa [--fase swapA]
        [--patron "TOMAS/A/{t}_A_v{v}.png"] [--destino TOMAS/APROBADAS]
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

from PIL import Image


def cargar(p):
    d = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    return d.get("data", d) if isinstance(d, dict) else d


ap = argparse.ArgumentParser()
ap.add_argument("--mesa", required=True)
ap.add_argument("--fase", default="swapA")
ap.add_argument("--patron", default="TOMAS/A/{t}_A_v{v}.png")
ap.add_argument("--destino", default="TOMAS/APROBADAS")
ap.add_argument("--manual", default="TOMAS/MANUAL")
a = ap.parse_args()
dest = pathlib.Path(a.destino)
dest.mkdir(parents=True, exist_ok=True)
origen = {}
faltan = []
for p in sorted((pathlib.Path(a.mesa) / "items").glob("*.json")):
    it = cargar(p)
    if it.get("fase") != a.fase:
        continue
    t = it.get("titulo") or p.stem
    fuente, src = None, None
    mdir = pathlib.Path(a.manual) / t
    if mdir.is_dir():
        fin = [f for f in mdir.iterdir() if "_vfinal" in f.stem and f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")]
        if fin:
            src, fuente = sorted(fin)[-1], "manual"
    if src is None and not it.get("manual"):
        ap_ = [r for r in it.get("resultados", []) if r.get("estado") == "aprobado"]
        if ap_:
            v = max(r.get("v", 1) for r in ap_)
            cand = pathlib.Path(a.patron.format(t=t, v=v))
            if cand.exists():
                src, fuente = cand, f"automatica v{v}"
    if src is None:
        faltan.append(t + (" (manual)" if it.get("manual") else ""))
        continue
    im = Image.open(src)
    w, h = im.size
    aviso = []
    if abs(w / h - 9 / 16) > 0.01:
        aviso.append(f"no es 9:16 ({w}x{h})")
    if w < 1080:
        aviso.append(f"ancho menor de 1080 ({w})")
    out = dest / f"{t}.png"
    im.convert("RGB").save(out) if src.suffix.lower() != ".png" else shutil.copy2(src, out)
    origen[t] = {"fuente": fuente, "fichero": str(src).replace("\\", "/"), "tam": [w, h], "avisos": aviso}
    print(f"{t}: {fuente} <- {src.name}" + (("  AVISO: " + "; ".join(aviso)) if aviso else ""))
(dest / "origen.json").write_text(json.dumps(origen, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(origen)} tomas en {dest}; pendientes: {', '.join(faltan) if faltan else 'ninguna'}")
