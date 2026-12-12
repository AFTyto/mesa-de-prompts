r"""Mesa de prompts - construye un jobs.json para gemini_run.py desde los documentos de la mesa.

El prompt final es exactamente el que muestra la mesa:
    prompt_es + "\n\nConsideraciones: <texto>" (si hay) + "\n\n- <aditivo>" por cada aditivo activo.

Entrada: carpeta de la mesa descargada con ArtifactData (out_dir):
    <mesa>/items/<id>.json y <mesa>/config/aditivos.json
y un fichero de especificacion con los trabajos:
    [{"id": "gerardo", "key": "hoja_gerardo", "out": "CAST/gerardo_sheet_v1.png",
      "refs": ["CAST/gerardo_front.png"], "aspect_ratio": "16:9", "image_size": "2K",
      "sin_aditivos": []}]
"sin_aditivos" lista ids de aditivos que NO se envian (los que contradicen el prompt); se avisa por pantalla.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\construir_jobs.py --mesa _mesa --spec spec.json --out jobs.json

Local de Anton: no se commitea (herramientas/ esta excluida de git).
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import aditivos_meta as AM
import json
import pathlib
import sys


def cargar(p):
    d = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    return d.get("data", d) if isinstance(d, dict) else d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mesa", required=True)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    mesa = pathlib.Path(a.mesa)
    lista_ad = AM.cargar(mesa / "config")
    adit = {x["id"]: x["texto"] for x in lista_ad}
    spec = json.loads(pathlib.Path(a.spec).read_text(encoding="utf-8"))
    jobs = []
    for s in spec:
        it = cargar(mesa / "items" / f"{s['id']}.json")
        if it.get("manual"):
            print(f"AVISO {s['id']}: marcada Manual (se hace a mano en Flow): no se genera")
            continue
        if it.get("estado") != "aprobado":
            sys.exit(f"{s['id']}: el prompt no esta aprobado en la mesa")
        p = (it.get("prompt_es") or "").strip()
        if (it.get("consideraciones") or "").strip():
            p += "\n\nConsideraciones: " + it["consideraciones"].strip()
        omit = set(s.get("sin_aditivos", []))
        lineas = []
        for aid in AM.ids_de(it, lista_ad):
            if aid in omit:
                print(f"AVISO {s['id']}: aditivo {aid} no se envia ({adit.get(aid)})")
                continue
            if aid in adit:
                lineas.append("- " + adit[aid])
        if lineas:
            p += "\n\n" + "\n".join(lineas)
        kind = s.get("kind", "image")
        job = {"key": s["key"], "kind": kind, "out": s["out"], "prompt": p,
               "refs": s.get("refs", []), "aspect_ratio": s["aspect_ratio"]}
        if kind == "video":   # fase 8: {"kind":"video","resolution":"360p","duration":10}
            job["resolution"] = s.get("resolution", "360p")
            job["duration"] = s["duration"]
        else:
            job["image_size"] = s["image_size"]
        jobs.append(job)
        print(f"OK {s['key']}: {len(p)} caracteres, {len(lineas)} aditivos, refs={s.get('refs', [])}")
    pathlib.Path(a.out).write_text(json.dumps({"jobs": jobs}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"escrito {a.out}")


if __name__ == "__main__":
    main()
