"""Escala a 1080p los clips APROBADOS de la mesa de prompts (fase 8) con el ESCALADOR PORTABLE (escalador_portable/escalar.py: receta de upscale basic, 65 % Nomos + 35 % lanczos + grano; sin ComfyUI). Uso (desde trabajo/videos/<Vxx>/):  python <repo>\\herramientas\\escalado\\escalar_mesa.py [--ids V_T05,V_T06] [--rehacer]
Por cada tarjeta V_T## toma el resultado API 360p APROBADO de mayor version, lo escala a TAKES_1080/T##_vN.mp4 (con su audio) y anota en el resultado el campo
`escalado` (ruta del 1080p) por la API de la mesa; la tarjeta pasa de «falta escalar a 1080» a «Toma terminada». Los clips que ya son >= 1080 (Flow, paquetes) se copian sin escalar.
Reanudable: salta lo que ya existe (salvo --rehacer). Una linea por clip, de uno en uno."""
import json
import pathlib
import shutil
import subprocess
import sys
import time
import urllib.request

proy = pathlib.Path(".").resolve()
repo = proy.parents[2]
args = sys.argv[1:]
ids = next((a.split("=", 1)[1].split(",") if a.startswith("--ids=") else args[args.index("--ids") + 1].split(",") for a in args if a.startswith("--ids")), None)
rehacer = "--rehacer" in args
OUT = proy / "TAKES_1080"
OUT.mkdir(exist_ok=True)
SERV = "http://127.0.0.1:8765"
MODELO = "2xNomosUni_span_multijpg_ldl.safetensors"


def ancho(p):
    return int(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width", "-of", "csv=p=0", str(p)]).decode().strip())


def actualizar(i, patch):
    patch = dict(patch, upd=int(time.time() * 1000))
    req = urllib.request.Request(f"{SERV}/api/doc/items/{i}", data=json.dumps({"op": "update", "data": patch}).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    urllib.request.urlopen(req, timeout=10).read()


hechos = fallos = 0
for p in sorted((proy / "_mesa_local" / "items").glob("V_T*.json"), key=lambda x: int("".join(c for c in x.stem if c.isdigit()))):
    i = p.stem
    if ids and i not in ids:
        continue
    d = json.loads(p.read_text(encoding="utf-8"))
    ok = [r for r in d.get("resultados", []) if r.get("estado") == "aprobado" and r.get("path", "").lower().endswith(".mp4")]
    if not ok:
        continue
    r = max(ok, key=lambda x: x.get("v", 0))
    src = proy / r["path"]
    if not src.exists():
        print(f"[{i}] falta el clip {r['path']}", flush=True)
        fallos += 1
        continue
    dst = OUT / src.name
    if dst.exists() and not rehacer:
        if not r.get("escalado"):
            r["escalado"] = f"TAKES_1080/{src.name}"
            actualizar(i, {"resultados": [r if x.get("v") == r.get("v") else x for x in d["resultados"]]})
        print(f"[{i}] ya escalado", flush=True)
        continue
    t0 = time.time()
    if ancho(src) >= 1080:
        shutil.copy2(src, dst)
        msg = "copiado (ya 1080)"
    else:
        run = subprocess.run([sys.executable, str(repo / "herramientas" / "escalado" / "escalador_portable" / "escalar.py"), str(src), "-o", str(dst)], capture_output=True, text=True)
        msg = ((run.stdout or "").strip().splitlines() or ["?"])[-1] if dst.exists() else "FALLO " + ((run.stdout or "") + (run.stderr or ""))[-200:]
    if dst.exists():
        r["escalado"] = f"TAKES_1080/{src.name}"
        actualizar(i, {"resultados": [r if x.get("v") == r.get("v") else x for x in d["resultados"]]})
        hechos += 1
    else:
        fallos += 1
    print(f"[{i}] v{r.get('v')} {msg} ({time.time() - t0:.0f} s)", flush=True)
print(f"FIN: {hechos} escalados, {fallos} con fallo", flush=True)
