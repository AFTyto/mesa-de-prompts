r"""Mesa de prompts - prepara el kit de cada toma marcada «Manual» (se hace a mano en Flow).

Uso (desde trabajo/videos/<Vxx>/, con _mesa/items/<id>.json descargados y spec_<fase>.json):
    python <repo>\herramientas\artefactos\mesa_de_prompts\preparar_manuales.py --mesa _mesa --spec spec_swapA.json \
        --ids A_T46 A_T47 [--destino TOMAS/MANUAL]

Por cada id crea <destino>/<titulo>/ con las referencias (las del spec: fotograma original, hojas, paquete),
el prompt final de la tarjeta en prompt_<titulo>.txt y un LEEME con la regla de la vfinal.
Si no se pasan --ids, usa los items de la mesa con manual=true.
"""
import argparse
import json
import pathlib
import shutil


def cargar(p):
    d = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    return d.get("data", d) if isinstance(d, dict) else d


ap = argparse.ArgumentParser()
ap.add_argument("--mesa", required=True)
ap.add_argument("--spec", required=True)
ap.add_argument("--ids", nargs="*")
ap.add_argument("--destino", default="TOMAS/MANUAL")
a = ap.parse_args()
mesa = pathlib.Path(a.mesa)
adit = {x["id"]: x["texto"] for x in cargar(mesa / "config" / "aditivos.json")["lista"]}
spec = {s["id"]: s for s in json.loads(pathlib.Path(a.spec).read_text(encoding="utf-8"))}
ids = a.ids or [p.stem for p in (mesa / "items").glob("*.json") if cargar(p).get("manual")]
for i in ids:
    it = cargar(mesa / "items" / f"{i}.json")
    t = it.get("titulo") or i
    d = pathlib.Path(a.destino) / t
    d.mkdir(parents=True, exist_ok=True)
    for n, ref in enumerate(spec[i]["refs"], 1):
        src = pathlib.Path(ref)
        shutil.copy2(src, d / f"ref{n}_{src.name}")
    p = (it.get("prompt_es") or "").strip()
    if (it.get("consideraciones") or "").strip():
        p += "\n\nConsideraciones: " + it["consideraciones"].strip()
    lin = ["- " + adit[x] for x in it.get("aditivos", []) if x in adit]
    if lin:
        p += "\n\n" + "\n".join(lin)
    (d / f"prompt_{t}.txt").write_text(p + "\n", encoding="utf-8-sig")
    (d / "LEEME.txt").write_text(
        f"{t}: toma manual (Flow).\r\nref1_* = fotograma original; las demas refs son las hojas de personaje y el paquete.\r\n"
        f"Deja aqui tus imagenes. La buena se llama {t}_vfinal.png (o .jpg): esa pasa a TOMAS/APROBADAS.\r\n",
        encoding="utf-8")
    print("kit", d)
