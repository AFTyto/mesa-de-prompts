r"""Mesa de prompts - CATALOGO CORTO DE SCRIPTS: una linea por script de la mesa (que hace + como se lanza), sacada de su docstring, para que Claude lo lea UNA vez
en vez de abrir cada .py o la referencia larga (docs/referencia_herramientas.md, ~110 KB).

Entrada:  los .py de esta carpeta (solo lee sus docstrings; no ejecuta nada).
Salida:   CATALOGO_SCRIPTS.md junto a este script (~3k tokens). Imprime solo cuantos scripts catalogo.
Uso (desde cualquier carpeta):  python <repo>\herramientas\artefactos\mesa_de_prompts\catalogo_scripts.py
Cuando NO usarlo: no sustituye al docstring completo; ante una duda, `python <script> --ayuda` o leer solo su docstring. Se regenera al anadir o cambiar un script.
"""
import ast
import pathlib
import re
import time

AQUI = pathlib.Path(__file__).resolve().parent


def linea(txt, n=170):
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt if len(txt) <= n else txt[: n - 1].rstrip() + "…"


filas = []
for p in sorted(AQUI.glob("*.py")):
    if p.name in ("catalogo_scripts.py",):
        continue
    try:
        doc = ast.get_docstring(ast.parse(p.read_text(encoding="utf-8"))) or ""
    except Exception:
        continue
    prim = doc.split("\n\n")[0] if doc else "(sin docstring)"
    prim = re.sub(r"^Mesa de prompts\s*-\s*", "", prim.strip())
    uso = ""
    m = re.search(r"^\s*(?:Uso[^:\n]*:)?\s*(python [^\n]*" + re.escape(p.name) + r"[^\n]*)", doc, re.M)
    if m:
        uso = re.sub(r"^python\s+\S*?" + re.escape(p.name), "python " + p.name, m.group(1)).strip()
    filas.append((p.name, linea(prim), linea(uso, 110)))

sal = ["# Catálogo de scripts de la mesa (generado; no editar)", "",
       f"Generado el {time.strftime('%d/%m/%Y')} con `catalogo_scripts.py`. Una línea por script: qué hace y cómo se lanza. **No abras un .py salvo para arreglarlo**; "
       "ante una duda lee solo su docstring o lanza `--ayuda`. Detalle completo: `docs/referencia_herramientas.md` (grande; no leer entero).", ""]
for n, d, u in filas:
    sal.append(f"- `{n}`: {d}" + (f" · `{u}`" if u else ""))
(AQUI / "CATALOGO_SCRIPTS.md").write_text("\n".join(sal) + "\n", encoding="utf-8")
print(f"{len(filas)} scripts catalogados -> CATALOGO_SCRIPTS.md ({(AQUI / 'CATALOGO_SCRIPTS.md').stat().st_size} bytes)")
