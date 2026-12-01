r"""Mesa de prompts - VERIFICA que la documentacion (docs/*.md) no miente: todo script, ejemplo, nota del anexo y documento que se nombra existe, y no hay claves en la carpeta de docs
ni en las herramientas.

Uso:  python <repo>\herramientas\artefactos\mesa_de_prompts\verificar_documentacion.py
Sale con codigo 1 si encuentra algo que no existe o un posible secreto."""
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[3]
MESA = pathlib.Path(__file__).resolve().parent
DOCS = MESA / "docs"
scripts = {p.name for p in (REPO / "herramientas").rglob("*.py") if not (set(p.parts) & {".venv", "_prueba", "_web", "_comparacion", "node_modules"})} | {p.name for p in (REPO / ".claude" / "skills" / "drama-ad-machine" / "scripts").glob("*.py")}
otros = {p.name for p in MESA.iterdir()} | {p.name for p in (MESA / "plantilla_proyecto").iterdir()}
anexo = {p.stem for p in (DOCS / "anexo_reglas").glob("*.md")}
ejemplos = {p.name for p in (DOCS / "ejemplos").iterdir()}
docs = {p.name for p in DOCS.glob("*.md")}
# nombres que se citan como ejemplos o que no son ficheros del repo (comandos, ficheros de proyecto, etc.)
IGNORAR = {"x.py", "script.py", "<script>.py", "servidor_local.py"}
fallos, revisados = [], 0
for md in sorted(DOCS.glob("*.md")):
    if md.name in ("referencia_herramientas.md",):
        continue
    txt = md.read_text(encoding="utf-8")
    for tok in set(re.findall(r"`([^`\n]+)`", txt)):
        t = tok.strip()
        revisados += 1
        for nombre in re.findall(r"([A-Za-z0-9_\-]+\.py)\b", t):
            if nombre not in scripts and nombre not in IGNORAR and nombre not in otros:
                fallos.append((md.name, f"script no existe: {nombre}"))
        m = re.fullmatch(r"ejemplos/([^\s]+)", t)
        if m and m.group(1) not in ejemplos:
            fallos.append((md.name, f"ejemplo no existe: {t}"))
        if re.fullmatch(r"(regla|norma|flujo|herramienta|receta|estandar|swap|escalado|color|permiso|referencia)-[a-z0-9\-]+", t) and t not in anexo:
            fallos.append((md.name, f"nota del anexo no existe: {t}"))
        m = re.fullmatch(r"(\d\d_[A-Z_]+\.md|00_LEEME_PRIMERO\.md)", t)
        if m and m.group(1) not in docs:
            fallos.append((md.name, f"documento no existe: {t}"))
for nombre in ("REGLAS_PROMPT_OMNI.md", "FLUJO_MESA.md", "LEEME.md", "requirements_mesa.txt", "verificar_instalacion.py", "empaquetar_mesa.py", "generar_referencia_herramientas.py", "plantilla_proyecto"):
    if nombre not in otros:
        fallos.append(("(estructura)", f"falta {nombre} en mesa_de_prompts"))
# secretos en docs y herramientas
SECRETOS = re.compile(r"(sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_\-]{30,}|xi-api-key\s*[:=]\s*\S{10,}|Bearer\s+[A-Za-z0-9._\-]{30,}|(?:API_KEY|SECRET|TOKEN)\s*=\s*[\"']?[A-Za-z0-9_\-]{24,})")
sec = []
for base in (DOCS, REPO / "herramientas"):
    for f in base.rglob("*"):
        if f.is_file() and f.suffix in (".md", ".py", ".txt", ".json", ".ps1", ".bat", ".html") and "__pycache__" not in f.parts and not (set(f.parts) & {".venv", "_prueba", "_web", "_comparacion", "node_modules"}):
            try:
                for i, l in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                    if SECRETOS.search(l):
                        sec.append((str(f.relative_to(REPO)), i, l[:70]))
            except Exception:
                pass
print(f"Referencias revisadas: {revisados} | scripts conocidos: {len(scripts)} | notas del anexo: {len(anexo)} | ejemplos: {len(ejemplos)}")
print(f"FALLOS de referencias: {len(fallos)}")
for d, m in fallos:
    print("  -", d, "|", m)
print(f"POSIBLES SECRETOS: {len(sec)}")
for f, i, l in sec[:10]:
    print("  -", f, i, l)
sys.exit(1 if (fallos or sec) else 0)
