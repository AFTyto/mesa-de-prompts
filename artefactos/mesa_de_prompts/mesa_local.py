r"""Mesa de prompts LOCAL - utilidades para Claude (editan los .json de _mesa_local/items; la pagina se refresca sola).

Uso (desde trabajo/videos/<Vxx>/):
  python <repo>\herramientas\artefactos\mesa_de_prompts\mesa_local.py add --id B_T61 --path TOMAS/B/T61_B_v5.png --version 5 \
         [--origen prompt|retoque] [--de 4] [--estado pendiente] --prompt "texto enviado"
  python ...\mesa_local.py set --id B_T61 --json "{\"estado\": \"pendiente\", \"nota_estado\": \"...\"}"
  python ...\mesa_local.py ver  --id B_T61           (imprime la pieza)
  python ...\mesa_local.py estados [--fase broll]     (id, estado, resultados y estado de cada uno)
Las rutas `path` son relativas al proyecto (TOMAS/B/..png) o a _mesa_local/media (res/..png).
"""
import argparse
import json
import os
import pathlib
import tempfile

ITEMS = pathlib.Path("_mesa_local/items")


def cargar(i):
    p = ITEMS / f"{i}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    return p, (d.get("data", d) if "data" in d and len(d) <= 3 else d)


def guardar(p, d):
    fd, tmp = tempfile.mkstemp(dir=str(p.parent), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=["add", "set", "ver", "estados", "quitar", "res-estado"])
    ap.add_argument("--id")
    ap.add_argument("--path")
    ap.add_argument("--version", type=int)
    ap.add_argument("--origen", default="prompt", choices=["prompt", "retoque"])
    ap.add_argument("--de", type=int)
    ap.add_argument("--estado", default="pendiente")
    ap.add_argument("--prompt", default="")
    ap.add_argument("--json")
    ap.add_argument("--fase")
    ap.add_argument("--nota", default="", help="nota inicial de la generacion (p. ej. resumen del QC)")
    ap.add_argument("--via", choices=["api", "flow"], help="solo fase video: de donde sale el clip")
    ap.add_argument("--res", help="solo fase video: 360p, 720p, 1080p...")
    ap.add_argument("--coste", type=float, help="solo fase video: USD gastados en esta generacion (API)")
    ap.add_argument("--creditos", type=float, help="solo fase video: creditos de Flow")
    a = ap.parse_args()
    if a.accion == "estados":
        for p in sorted(ITEMS.glob("*.json")):
            d = json.loads(p.read_text(encoding="utf-8"))
            if a.fase and d.get("fase") != a.fase:
                continue
            rs = " ".join(f"v{r.get('v')}:{r.get('estado')}" for r in d.get("resultados", []))
            print(f"{p.stem:24} {d.get('estado','-'):10} {'MANUAL ' if d.get('manual') else ''}{rs}")
        return
    p, d = cargar(a.id)
    if a.accion == "ver":
        print(json.dumps(d, ensure_ascii=False, indent=2))
    elif a.accion == "res-estado":   # res-estado --id X --version N --estado aprobado|corregir|pendiente
        n = 0
        for x in d.get("resultados", []):
            if x.get("v") == a.version:
                x["estado"] = a.estado
                n += 1
        guardar(p, d)
        print("OK", a.id, f"v{a.version} ->", a.estado, f"({n} cambiado)")
    elif a.accion == "quitar":
        antes = len(d.get("resultados", []))
        d["resultados"] = [x for x in d.get("resultados", []) if x.get("v") != a.version]
        guardar(p, d)
        print("OK", a.id, f"quitada la version {a.version}:", antes, "->", len(d["resultados"]))
    elif a.accion == "set":
        d.update(json.loads(a.json))
        guardar(p, d)
        print("OK", p)
    else:
        r = {"path": a.path, "v": a.version, "origen": a.origen, "estado": a.estado, "nota": a.nota, "prompt": a.prompt}
        if a.de:
            r["de"] = a.de
        if a.via:
            import datetime
            r.update({"via": a.via, "fecha": datetime.date.today().isoformat()})
            for k, v in (("res", a.res), ("coste_usd", a.coste), ("creditos", a.creditos)):
                if v is not None:
                    r[k] = v
        rs = [x for x in d.get("resultados", []) if x.get("v") != a.version] + [r]
        d["resultados"] = sorted(rs, key=lambda x: x.get("v", 0))
        guardar(p, d)
        print("OK", a.id, "->", len(d["resultados"]), "resultados")


if __name__ == "__main__":
    main()
