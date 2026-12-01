r"""Mesa de prompts - resume la revision de Anton: estado y nota de cada resultado y de cada prompt.

Uso (desde trabajo/videos/<Vxx>/, con las tarjetas descargadas en _mesa/rev/items):
    python <repo>\herramientas\artefactos\mesa_de_prompts\ver_revision.py [--dir _mesa/rev/items] [--out revision.txt]
"""
import argparse
import json
import pathlib

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default="_mesa/rev/items")
ap.add_argument("--out", default="revision.txt")
a = ap.parse_args()
out, cuenta = [], {}
for p in sorted(pathlib.Path(a.dir).glob("*.json")):
    d = json.loads(p.read_text(encoding="utf-8"))
    d = d.get("data", d)
    lin = []
    for r in d.get("resultados", []):
        cuenta[r.get("estado")] = cuenta.get(r.get("estado"), 0) + 1
        if r.get("estado") != "pendiente" or (r.get("nota") or "").strip():
            lin.append(f"   v{r.get('v')} [{r.get('estado')}] {r.get('nota') or ''}")
    if (d.get("nota_estado") or "").strip() and not d["nota_estado"].startswith("Aplicado"):
        lin.append(f"   nota del prompt: {d['nota_estado']}")
    if lin:
        out.append(f"{p.stem} (prompt {d.get('estado')})\n" + "\n".join(lin))
pathlib.Path(a.out).write_text("resultados por estado: " + str(cuenta) + "\n\n" + "\n\n".join(out), encoding="utf-8")
print(cuenta, len(out), "tarjetas con algo")
