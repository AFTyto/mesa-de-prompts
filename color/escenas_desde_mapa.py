"""Agrupa los planos de un MAPA_PLANOS.json por escenario (campo "escenario") y escribe escenas.json para igualar_color.py.
uso: python escenas_desde_mapa.py MAPA_PLANOS.json > escenas.json
Los ids son los nombres de fichero de cada plano: clip0001 ... clip0133, clip134a, clip134b, clip135a, clip135b, clip136
(los mismos nombres que REFERENCIA/frames/ y que deben llevar las imagenes generadas)."""
import json, sys

mapa = json.load(open(sys.argv[1], encoding="utf-8"))
esc = {}
for m in mapa:
    n = str(m["n"])
    i = "clip" + (n.zfill(4) if n.isdigit() else n)
    esc.setdefault(m["escenario"], []).append(i)
nombres = {k: "".join(c if c.isalnum() else "_" for c in k)[:40].strip("_") for k in esc}
print(json.dumps({nombres[k]: v for k, v in esc.items()}, ensure_ascii=False, indent=1))
