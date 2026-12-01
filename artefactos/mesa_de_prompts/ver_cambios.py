r"""Mesa de prompts - resume lo que Anton ha cambiado en cada tarjeta respecto al prompt sembrado.

Uso (desde trabajo/videos/<Vxx>/, con _mesa/actual/items/*.json recien descargados y _mesa/patch/*.json = lo sembrado):
    python <repo>\herramientas\artefactos\mesa_de_prompts\ver_cambios.py [--base _mesa/patch] [--actual _mesa/actual/items] [--out cambios.txt]
Para cada tarjeta con algo distinto (prompt, consideraciones, nota, aditivos, estado, manual, notas de resultados)
escribe el detalle, con las palabras anadidas (+) y quitadas (-) del prompt.
"""
import argparse
import difflib
import json
import pathlib

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="_mesa/patch")
ap.add_argument("--actual", default="_mesa/actual/items")
ap.add_argument("--out", default="cambios.txt")
a = ap.parse_args()


def cargar(p):
    d = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    return d.get("data", d)


out = []
for p in sorted(pathlib.Path(a.actual).glob("*.json")):
    it = cargar(p)
    b = pathlib.Path(a.base) / p.name
    base = cargar(b)["prompt_es"] if b.exists() else ""
    cur = it.get("prompt_es", "")
    lin = []
    if base and cur.strip() != base.strip():
        sm = difflib.SequenceMatcher(None, base.split(), cur.split())
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag != "equal":
                lin.append(f"   prompt [{tag}] -: {' '.join(base.split()[i1:i2])!r}  +: {' '.join(cur.split()[j1:j2])!r}")
    if (it.get("consideraciones") or "").strip():
        lin.append(f"   consideraciones: {it['consideraciones']!r}")
    if (it.get("nota_estado") or "").strip():
        lin.append(f"   nota_estado: {it['nota_estado']!r}")
    if it.get("estado") not in ("pendiente",):
        lin.append(f"   estado: {it.get('estado')}")
    if it.get("manual"):
        lin.append("   MANUAL")
    ad = it.get("aditivos", [])
    if ad != ["amwqx4uj9", "amwqx570j", "asubs1"]:
        lin.append(f"   aditivos: {ad}")
    if lin:
        out.append(f"{p.stem} ({it.get('subtitulo', '')[:60]})\n" + "\n".join(lin))
pathlib.Path(a.out).write_text("\n\n".join(out) or "sin cambios", encoding="utf-8")
print(len(out), "tarjetas con cambios ->", a.out)
