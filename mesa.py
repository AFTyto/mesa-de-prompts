r"""Mesa de prompts - comando unico: instalar, actualizar, comprobar (doctor), crear proyecto y abrir.

Esta carpeta (`herramientas/`) es un repo de git que vive dentro del repo `creative` (que la ignora). Se llama desde la raiz de `creative`:

    python herramientas/mesa.py instalar              primera vez: paquetes, modelos, escalador, reglas locales y doctor
    python herramientas/mesa.py actualizar            git pull + modelos nuevos (y borra los que ya no se usan) + paquetes si cambiaron
    python herramientas/mesa.py doctor                comprueba Python, ffmpeg, claves, modelos y version (no imprime nunca una clave)
    python herramientas/mesa.py nuevo V700            crea trabajo/videos/V700 desde la plantilla
    python herramientas/mesa.py abrir [V700]          arranca la mesa de ese proyecto (o del unico/ultimo que haya)
    python herramientas/mesa.py version               version instalada y si hay una nueva

Solo usa la libreria estandar de Python (puede ejecutarse antes de instalar nada). Las claves NO se tocan: cada editor ya las tiene en el .env de su repo `creative`.
"""
import argparse
import hashlib
import importlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parent          # .../herramientas
REPO = RAIZ.parent                                        # raiz de creative
ESTADO = RAIZ / ".estado"
MESA = RAIZ / "artefactos" / "mesa_de_prompts"


def git(*a, check=False):
    return subprocess.run(["git", "-C", str(RAIZ), *a], capture_output=True, text=True, check=check)


def version():
    try:
        return (RAIZ / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return "?"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def manifiesto():
    return json.loads((RAIZ / "modelos.json").read_text(encoding="utf-8")).get("modelos", [])


# ------------------------------------------------------------------ modelos
def sincronizar_modelos():
    """Descarga los modelos del manifiesto que falten o cambiaron, y borra los que estaban instalados antes y ya no figuran (solo ficheros de modelos.json)."""
    ESTADO.mkdir(exist_ok=True)
    reg = ESTADO / "modelos_instalados.json"
    previos = json.loads(reg.read_text(encoding="utf-8")) if reg.exists() else {}
    actuales = {}
    for m in manifiesto():
        dst = RAIZ / m["archivo"]
        actuales[m["archivo"]] = m["sha256"]
        if dst.exists() and sha256(dst) == m["sha256"]:
            print(f"  [OK]    modelo {m['id']}")
            continue
        if m.get("en_repo") or not m.get("url"):
            print(f"  [FALTA] modelo {m['id']}: debia venir en git y no esta o esta distinto -> python herramientas/mesa.py actualizar")
            continue
        print(f"  [DESCARGA] {m['id']} <- {m['url']}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_suffix(dst.suffix + ".part")
        req = urllib.request.Request(m["url"], headers={"User-Agent": "mesa-de-prompts"})
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
        if sha256(tmp) != m["sha256"]:
            tmp.unlink(missing_ok=True)
            print(f"  [ERROR] {m['id']}: la descarga no coincide con el sha256 del manifiesto; no se instala")
            actuales.pop(m["archivo"], None)
            continue
        os.replace(tmp, dst)
        print(f"  [OK]    {m['id']} descargado")
    for archivo in previos:
        if archivo not in actuales:
            f = RAIZ / archivo
            if f.exists() and RAIZ in f.resolve().parents:
                f.unlink()
                print(f"  [BORRADO] modelo antiguo que ya no se usa: {archivo}")
    reg.write_text(json.dumps(actuales, indent=1), encoding="utf-8")


# ------------------------------------------------------------------ paquetes
def pip_requisitos(forzar=False):
    req = RAIZ / "requirements.txt"
    h = hashlib.sha256(req.read_bytes()).hexdigest()
    ESTADO.mkdir(exist_ok=True)
    marca = ESTADO / "requirements.sha256"
    if not forzar and marca.exists() and marca.read_text().strip() == h:
        print("  [OK]    paquetes de Python al dia")
        return
    print("  [PIP]   instalando paquetes de Python (requirements.txt)...")
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(req)])
    if r.returncode != 0:
        print("  [PIP]   reintento con --user")
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--user", "-r", str(req)])
    if r.returncode == 0:
        marca.write_text(h)
    else:
        print("  [ERROR] pip fallo; revisa la salida de arriba")


def escalador_listo():
    """Crea el .venv del escalador (onnxruntime) ahora y no al aprobar el primer clip."""
    esc = RAIZ / "escalado" / "escalador_portable" / "escalar.py"
    if not esc.exists():
        print("  [FALTA] escalador portable")
        return
    r = subprocess.run([sys.executable, str(esc), "--info"], capture_output=True, text=True)
    ult = [l for l in (r.stdout + r.stderr).strip().splitlines() if l.strip()][-3:]
    print("  [OK]    escalador listo" if r.returncode == 0 else "  [ERROR] escalador: " + " | ".join(ult))
    for l in ult:
        print("          " + l)


def excluir_en_git_de_creative():
    """`herramientas/` y la CLAUDE.local.md no deben aparecer como cambios en el repo creative (ni romper el git pull del arranque)."""
    ex = REPO / ".git" / "info" / "exclude"
    if not ex.parent.exists():
        return
    txt = ex.read_text(encoding="utf-8") if ex.exists() else ""
    nuevas = [l for l in ("herramientas/", "CLAUDE.local.md") if l not in txt.splitlines()]
    if nuevas:
        ex.write_text(txt.rstrip("\n") + "\n# mesa de prompts (repo propio)\n" + "\n".join(nuevas) + "\n", encoding="utf-8")
        print("  [OK]    .git/info/exclude de creative: " + ", ".join(nuevas))


def claude_local():
    """CLAUDE.local.md (personal, no versionado) apunta a las reglas de la mesa para que el Claude de cada editor las cargue siempre."""
    f = REPO / "CLAUDE.local.md"
    linea = "@herramientas/artefactos/mesa_de_prompts/CLAUDE_MESA.md"
    txt = f.read_text(encoding="utf-8") if f.exists() else ""
    if linea not in txt:
        f.write_text((txt.rstrip("\n") + "\n\n" if txt.strip() else "") + "# Mesa de prompts (instalada por herramientas/mesa.py)\n" + linea + "\n", encoding="utf-8")
        print("  [OK]    CLAUDE.local.md enlaza CLAUDE_MESA.md")


# ------------------------------------------------------------------ doctor
def clave(nombre):
    if os.environ.get(nombre):
        return True
    env = REPO / ".env"
    if env.exists():
        for l in env.read_text(encoding="utf-8", errors="ignore").splitlines():
            if l.startswith(nombre + "=") and l.split("=", 1)[1].strip():
                return True
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return bool(winreg.QueryValueEx(k, nombre)[0])
    except Exception:
        return False


def doctor():
    importlib.invalidate_caches()
    mal = 0

    def ok(m):
        print(f"  [OK]        {m}")

    def falta(m, ayuda):
        nonlocal mal
        mal += 1
        print(f"  [FALTA]     {m}\n              -> {ayuda}")

    def opc(m, ayuda):
        print(f"  [OPCIONAL]  {m}\n              -> {ayuda}")

    print(f"Mesa de prompts v{version()}   repo creative: {REPO}\n\nPROGRAMAS")
    ok(f"Python {sys.version.split()[0]}") if sys.version_info >= (3, 10) else falta("Python", "hace falta 3.10 o superior")
    for exe in ("ffmpeg", "ffprobe"):
        ok(f"{exe} en el PATH") if shutil.which(exe) else falta(f"{exe} no esta en el PATH", "instalar ffmpeg 7.x (winget install Gyan.FFmpeg) y reabrir la terminal")
    ok("git") if shutil.which("git") else falta("git", "instalar git")
    print("\nPAQUETES")
    for mod, pip in (("PIL", "pillow"), ("cv2", "opencv-python"), ("numpy", "numpy"), ("requests", "requests"), ("scipy", "scipy"), ("skimage", "scikit-image")):
        try:
            importlib.import_module(mod)
            ok(pip)
        except Exception:
            falta(pip, "python herramientas/mesa.py instalar")
    print("\nREPO CREATIVE Y MESA")
    for ruta, que in ((REPO / ".claude/skills/drama-ad-machine/scripts/gemini_run.py", "motor de imagenes y Omni (skill drama-ad-machine; viene con git pull de creative)"),
                      (MESA / "servidor_local.py", "servidor de la mesa"), (MESA / "index_local.html", "pagina de la mesa")):
        ok(que) if ruta.exists() else falta(que, "actualiza creative (git pull) y la mesa (python herramientas/mesa.py actualizar)")
    print("\nCLAVES (solo se comprueba que existan; no se imprimen)")
    if clave("GEMINI_API_KEY"):
        ok("GEMINI_API_KEY")
    else:
        falta("GEMINI_API_KEY", "ponla en el .env de creative (ver .env.example); imagenes y Omni")
    for v, para in (("ELEVENLABS_API_KEY", "transcripciones, QC de voz y voice changer"), ("MAGNIFIC_API_KEY", "Seedance 2.5 Pro")):
        if clave(v):
            ok(v)
        else:
            opc(v, f"para {para}: en el .env de creative")
    print("\nMODELOS")
    for m in manifiesto():
        f = RAIZ / m["archivo"]
        ok(m["id"]) if f.exists() and sha256(f) == m["sha256"] else falta(m["id"], "python herramientas/mesa.py actualizar")
    print("\nVERSION")
    d = git("rev-list", "--count", "HEAD..@{u}")
    n = d.stdout.strip()
    if d.returncode != 0:
        opc("no se pudo comparar con el repo remoto", "sin red o sin upstream; no es grave")
    elif n.isdigit() and int(n) > 0:
        opc(f"hay {n} cambio(s) nuevo(s) de la mesa", "python herramientas/mesa.py actualizar")
    else:
        ok(f"v{version()} al dia")
    print(f"\n{'TODO LISTO' if not mal else f'FALTAN {mal} cosas obligatorias'}")
    return 1 if mal else 0


# ------------------------------------------------------------------ comandos
def cmd_instalar(_):
    print(f"Instalando la mesa v{version()}\n")
    excluir_en_git_de_creative()
    claude_local()
    pip_requisitos()
    sincronizar_modelos()
    escalador_listo()
    print()
    return doctor()


def cmd_actualizar(_):
    antes = version()
    r = git("status", "--porcelain")
    if r.stdout.strip():
        print("Hay cambios locales sin guardar en herramientas/ (no se toca nada):\n" + r.stdout)
        print("Guardalos aparte o descartalos y repite. (Los datos de tus proyectos viven en trabajo/, no aqui.)")
        return 1
    p = git("pull", "--ff-only")
    print((p.stdout + p.stderr).strip())
    if p.returncode != 0:
        print("git pull fallo (sin red o historia distinta). No se cambio nada.")
        return 1
    pip_requisitos()
    sincronizar_modelos()
    escalador_listo()
    claude_local()
    print(f"\nMesa v{antes} -> v{version()}. Si la mesa estaba abierta, ciérrala y vuelve a abrirla (CERRAR_MESA.ps1 / ABRIR_MESA.bat) para cargar el codigo nuevo.")
    return 0


def cmd_nuevo(a):
    dst = REPO / "trabajo" / "videos" / a.nombre
    if dst.exists():
        print(f"{dst} ya existe; no se toca.")
        return 1
    shutil.copytree(MESA / "plantilla_proyecto", dst)
    print(f"Proyecto creado: {dst}\nAbrelo con:  python herramientas/mesa.py abrir {a.nombre}")
    return 0


def cmd_abrir(a):
    base = REPO / "trabajo" / "videos"
    if a.nombre:
        proy = base / a.nombre
    else:
        cand = [p for p in base.glob("*/_mesa_local") if p.is_dir()] if base.exists() else []
        if not cand:
            print("No hay proyectos con mesa. Crea uno: python herramientas/mesa.py nuevo V700")
            return 1
        proy = max(cand, key=lambda p: p.stat().st_mtime).parent
    if not (proy / "_mesa_local").exists():
        print(f"{proy} no tiene _mesa_local (¿nombre mal escrito?).")
        return 1
    return subprocess.call([sys.executable, str(MESA / "servidor_local.py"), "--proyecto", str(proy)])


def cmd_version(_):
    print(f"Mesa de prompts v{version()}")
    git("fetch", "--quiet")
    n = git("rev-list", "--count", "HEAD..@{u}").stdout.strip()
    print(f"Hay {n} cambio(s) nuevo(s): python herramientas/mesa.py actualizar" if n.isdigit() and int(n) > 0 else "Al dia.")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("instalar").set_defaults(f=cmd_instalar)
    sp.add_parser("actualizar").set_defaults(f=cmd_actualizar)
    sp.add_parser("doctor").set_defaults(f=lambda a: doctor())
    sp.add_parser("version").set_defaults(f=cmd_version)
    n = sp.add_parser("nuevo")
    n.add_argument("nombre")
    n.set_defaults(f=cmd_nuevo)
    o = sp.add_parser("abrir")
    o.add_argument("nombre", nargs="?")
    o.set_defaults(f=cmd_abrir)
    a = ap.parse_args()
    sys.exit(a.f(a))


if __name__ == "__main__":
    main()
