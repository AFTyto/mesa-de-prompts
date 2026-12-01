r"""Mesa de prompts - genera docs/referencia_herramientas.md: la referencia de TODAS las herramientas (uso, entradas, salidas, dependencias) a partir de sus docstrings.
Asi la documentacion no se desactualiza: cuando se anade o cambia una herramienta, se vuelve a lanzar.

Uso (desde cualquier carpeta):  python <repo>\herramientas\artefactos\mesa_de_prompts\generar_referencia_herramientas.py
Recorre herramientas/**/*.py (menos _archivo y __pycache__) y .claude/skills/drama-ad-machine/scripts/*.py."""
import ast
import pathlib
import re
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[3]
SALIDA = pathlib.Path(__file__).resolve().parent / "docs" / "referencia_herramientas.md"
STD = set(sys.stdlib_module_names)
bases = [REPO / "herramientas", REPO / ".claude" / "skills" / "drama-ad-machine" / "scripts"]

L = ["# Referencia de herramientas (generada de los docstrings)", "",
     f"Generada el {time.strftime('%d/%m/%Y %H:%M')} con `generar_referencia_herramientas.py`. No editar a mano: se regenera. Para el mapa por propósito, ver `04_HERRAMIENTAS.md`.", ""]
total, actual = 0, None
for base in bases:
    for f in sorted(base.rglob("*.py")):
        if "__pycache__" in f.parts or "_archivo" in f.parts or set(f.parts) & {".venv", "_prueba", "_web", "_comparacion", "node_modules"}:
            continue
        try:
            src = f.read_text(encoding="utf-8")
            tree = ast.parse(src)
        except Exception as e:
            continue
        rel = f.relative_to(REPO)
        carpeta = str(rel.parent).replace("\\", "/")
        if carpeta != actual:
            L += ["", f"## {carpeta}", ""]
            actual = carpeta
        doc = (ast.get_docstring(tree) or "(sin docstring)").strip().splitlines()
        mods = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                mods.update(a.name.split(".")[0] for a in n.names)
            elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
                mods.add(n.module.split(".")[0])
        ter = sorted(m for m in mods if m not in STD and m != "__future__")
        envs = sorted(set(re.findall(r"""(?:environ(?:\.get)?\(|environ\[|getenv\()\s*["']([A-Z_0-9]+)["']""", src)))
        L.append(f"### `{f.name}`")
        L.append("")
        for linea in doc[:16]:
            L.append("> " + linea.rstrip())
        if len(doc) > 16:
            L.append("> …")
        L.append("")
        L.append(f"Paquetes de terceros: {', '.join(ter) or 'ninguno'} · Variables de entorno: {', '.join(envs) or 'ninguna'} · {len(src.splitlines())} líneas")
        L.append("")
        total += 1
SALIDA.parent.mkdir(parents=True, exist_ok=True)
SALIDA.write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"{total} herramientas documentadas -> {SALIDA}")
