"""Lanza las tomas de Omni UNA DETRAS DE OTRA (sin concurrencia), en orden de plano, hasta que se acabe la cuota. No repite ninguna (si el .mp4 existe se salta y un fallo no se reintenta).
uso (desde la raiz del repo): python lanzar_tomas.py V561 [resolucion=360p] [--saltar P082,P084,...] [--max N]
  Cada toma usa trabajo/videos/<V>/TOMAS/jobs_<plano>.json con la resolucion cambiada. Para al primer 429 / cuota / facturacion; los fallos de politica se anotan y sigue con la siguiente.
  Registro en TOMAS/log_lanzamiento.txt (una linea por toma: OK / FAIL politica / FAIL otro / PARADA cuota)."""
import json, re, subprocess, sys, time
from pathlib import Path

args = [a for a in sys.argv[1:] if not a.startswith("--")]
V = args[0]
res = args[1] if len(args) > 1 else "360p"
saltar = set(sys.argv[sys.argv.index("--saltar") + 1].split(",")) if "--saltar" in sys.argv else set()
maximo = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 10**6
T = Path("trabajo/videos") / V / "TOMAS"
RUN = Path(".claude/skills/drama-ad-machine/scripts/gemini_run.py")
LOG = T / "log_lanzamiento.txt"


def anota(s):
    print(s, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(time.strftime("%H:%M:%S ") + s + "\n")


def clave(f):
    m = re.match(r"jobs_P(\d+)([A-Z]?)\.json", f.name)
    return (int(m.group(1)), m.group(2))


hechas = 0
for f in sorted(T.glob("jobs_P*.json"), key=clave):
    job = json.load(open(f, encoding="utf-8"))["jobs"][0]
    i = job["key"]
    if i in saltar:
        anota(f"{i} SALTADA (paquete: a mano en 1080)")
        continue
    if Path(job["out"]).exists():
        continue
    if hechas >= maximo:
        break
    job["resolution"] = res
    tmp = T / f"_job_{i}.json"
    json.dump({"jobs": [job]}, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    r = subprocess.run([sys.executable, str(RUN), "--jobs", str(tmp), "--concurrency", "1"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    texto = (r.stdout or "") + (r.stderr or "")
    hechas += 1
    if Path(job["out"]).exists():
        anota(f"{i} OK {job['duration']} s {res}")
    elif re.search(r"429|quota|RESOURCE_EXHAUSTED|billing|outstanding balance|rate.?limit", texto, re.I) and not re.search(r"moderation|safety|policy", texto, re.I):
        anota(f"{i} PARADA cuota/facturacion: {texto.strip()[-300:]}")
        break
    elif re.search(r"moderation|safety|policy|blocked|sensitive", texto, re.I):
        anota(f"{i} FAIL politica: {texto.strip()[-200:]}")
    else:
        anota(f"{i} FAIL otro: {texto.strip()[-200:]}")
    tmp.unlink(missing_ok=True)
anota(f"FIN: {hechas} tomas lanzadas en esta tanda")
