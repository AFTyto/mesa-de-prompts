"""Resume la estructura de un JSON grande (claves, tipos, longitudes y los primeros elementos) para poder leerlo sin cargarlo entero.
uso (desde la raiz del repo): python herramientas/premiere/resumir_json.py <entrada.json> <salida.txt> [--prof=4] [--muestras=2]
Cada lista se muestra con su longitud y sus primeros --muestras elementos; las cadenas largas se cortan a 120 caracteres."""
import json
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
op = lambda n, d: next((int(a.split("=", 1)[1]) for a in sys.argv if a.startswith(n + "=")), d)
PROF, MUES = op("--prof", 4), op("--muestras", 2)
datos = json.loads(src.read_text(encoding="utf-8-sig"))
lin = []


def rec(x, ind, nombre, nivel):
    pad = "  " * ind
    if isinstance(x, dict):
        lin.append(f"{pad}{nombre} {{dict {len(x)} claves}}")
        if nivel < PROF:
            for k, v in x.items():
                rec(v, ind + 1, str(k), nivel + 1)
    elif isinstance(x, list):
        lin.append(f"{pad}{nombre} [lista {len(x)}]")
        if nivel < PROF:
            for i, v in enumerate(x[:MUES]):
                rec(v, ind + 1, f"[{i}]", nivel + 1)
    else:
        s = json.dumps(x, ensure_ascii=False)
        lin.append(f"{pad}{nombre}: {s[:120]}")


rec(datos, 0, "raiz", 0)
out.write_text("\n".join(lin), encoding="utf-8")
print(len(lin), "lineas ->", out)
