r"""Mesa de prompts - construye un jobs.json de gemini_run.py desde las tarjetas de UNA FASE de la mesa local, con el prompt tal cual
esta ahora en la tarjeta (prompt_es + "Consideraciones: ..." si hay) y sus refs en orden.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\jobs_desde_mesa.py --fase swapA --destino "TOMAS/SWAP/{t}_swap_v{v}.png" --v 1 \
           [--solo T01 T05] [--salida jobs_swap.json] [--aspect 9:16] [--size 2K]
`{t}` = titulo corto de la tarjeta (T01...) sacado del id (S_T01 -> T01). Las rutas de las refs son relativas al proyecto o a
_mesa_local/media. Las salidas van relativas a la raiz del repo (donde esta .env), como pide gemini_run.py.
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

ap = argparse.ArgumentParser()
ap.add_argument("--fase", required=True)
ap.add_argument("--destino", required=True)
ap.add_argument("--v", type=int, default=1)
ap.add_argument("--solo", nargs="*")
ap.add_argument("--salida", default="jobs_desde_mesa.json")
ap.add_argument("--aspect", default="9:16")
ap.add_argument("--size", default="2K")
a = ap.parse_args()

aqui = pathlib.Path.cwd().resolve()
raiz = next(p for p in [aqui, *aqui.parents] if (p / ".env").exists())
rel = aqui.relative_to(raiz).as_posix()
media = aqui / "_mesa_local" / "media"


def local(ruta):
    for base in (aqui, media):
        if (base / ruta).is_file():
            return (base / ruta).relative_to(raiz).as_posix()
    raise SystemExit(f"no encuentro la referencia {ruta}")


jobs = []
for f in sorted((aqui / "_mesa_local" / "items").glob("*.json"), key=lambda p: json.loads(p.read_text(encoding="utf-8")).get("orden", 0)):
    d = json.loads(f.read_text(encoding="utf-8"))
    if d.get("fase") != a.fase:
        continue
    t = f.stem.split("_", 1)[-1]
    if a.solo and t not in a.solo:
        continue
    p = (d.get("prompt_es") or "").strip()
    if (d.get("consideraciones") or "").strip():
        p += "\n\nConsideraciones: " + d["consideraciones"].strip()
    jobs.append({"key": f"{a.fase}_{t}_v{a.v}", "kind": "image", "out": f"{rel}/" + a.destino.format(t=t, v=a.v), "prompt": p,
                 "refs": [local(r["path"]) for r in d.get("refs", [])], "aspect_ratio": a.aspect, "image_size": a.size})
pathlib.Path(a.salida).write_text(json.dumps({"jobs": jobs}, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(jobs), "jobs ->", a.salida)
