r"""Mesa de prompts - prepara los JSON de resultados para subirlos a la mesa con ArtifactData.

Para cada trabajo de la especificacion crea <mesa>/res_<id>.json con
    {"resultados": [<resultados previos del item> + el nuevo]}
donde el nuevo lleva path publicado, version, origen, estado "pendiente" y el prompt exacto enviado
(el del jobs.json). Despues se suben con ArtifactData batch/update usando file_path.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\resultados_a_mesa.py --mesa _mesa ^
        --jobs jobs_hojas.json --spec spec_hojas.json --prefijo hoja --version 1 [--origen prompt] [--de 1]

El path publicado es res/<prefijo>_<id>_v<version>.png (el fichero se publica con Artifact files).
"""
import argparse
import json
import pathlib


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mesa", required=True)
    ap.add_argument("--jobs", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--prefijo", required=True)
    ap.add_argument("--version", type=int, required=True)
    ap.add_argument("--origen", default="prompt", choices=["prompt", "retoque"])
    ap.add_argument("--de", type=int)
    a = ap.parse_args()
    mesa = pathlib.Path(a.mesa)
    jobs = {j["key"]: j for j in json.loads(pathlib.Path(a.jobs).read_text(encoding="utf-8"))["jobs"]}
    for s in json.loads(pathlib.Path(a.spec).read_text(encoding="utf-8")):
        item = json.loads((mesa / "items" / f"{s['id']}.json").read_text(encoding="utf-8"))
        item = item.get("data", item)
        nuevo = {"path": f"res/{a.prefijo}_{s['id']}_v{a.version}.png", "v": a.version, "origen": a.origen,
                 "estado": "pendiente", "nota": "", "prompt": jobs[s["key"]]["prompt"]}
        if a.de:
            nuevo["de"] = a.de
        res = [r for r in item.get("resultados", []) if r.get("v") != a.version] + [nuevo]
        out = mesa / f"res_{s['id']}.json"
        out.write_text(json.dumps({"resultados": res}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"OK {out} ({len(res)} resultados)  publicar: {nuevo['path']}")


if __name__ == "__main__":
    main()
