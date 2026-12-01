r"""Mesa de prompts - prepara el JSON para anadir UN resultado nuevo (conservando los anteriores con su estado y notas) a una tarjeta.
Para resultados que no salen de un jobs.json (p. ej. un ajuste de color local).

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\agregar_resultado.py --mesa _mesa/rev --id A_T67 --path res/swap_A_T67_v3.png \
        --version 3 --origen retoque --de 2 --prompt "Texto que explica como se hizo" [--prompt-es-json _mesa/rev/T03_prompt_nuevo.json]
Escribe <mesa>/res_<id>.json con {"resultados": [...]} y, si se pasa --prompt-es-json, tambien "prompt_es".
"""
import argparse
import json
import pathlib

ap = argparse.ArgumentParser()
ap.add_argument("--mesa", required=True)
ap.add_argument("--id", required=True)
ap.add_argument("--path", required=True)
ap.add_argument("--version", type=int, required=True)
ap.add_argument("--origen", default="prompt", choices=["prompt", "retoque"])
ap.add_argument("--de", type=int)
ap.add_argument("--prompt", required=True)
ap.add_argument("--prompt-es-json")
a = ap.parse_args()
mesa = pathlib.Path(a.mesa)
it = json.loads((mesa / "items" / f"{a.id}.json").read_text(encoding="utf-8"))
it = it.get("data", it)
nuevo = {"path": a.path, "v": a.version, "origen": a.origen, "estado": "pendiente", "nota": "", "prompt": a.prompt}
if a.de:
    nuevo["de"] = a.de
previo = mesa / f"res_{a.id}.json"
base = it.get("resultados", [])
if previo.exists():  # varias llamadas seguidas sobre la misma tarjeta se acumulan
    base = json.loads(previo.read_text(encoding="utf-8")).get("resultados", base)
res = [r for r in base if r.get("v") != a.version] + [nuevo]
out = {"resultados": res}
if a.prompt_es_json:
    out["prompt_es"] = json.loads(pathlib.Path(a.prompt_es_json).read_text(encoding="utf-8"))["prompt_es"]
(mesa / f"res_{a.id}.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("OK", mesa / f"res_{a.id}.json", len(res), "resultados")
