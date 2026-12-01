"""Deja todas las tomas aprobadas en 1080x1920: las de 360p pasan por el escalador portable (herramientas/escalado/escalador_portable/escalar.py: receta de upscale basic, 65 % Nomos + 35 % lanczos + grano; sin ComfyUI); las de 1080 se copian tal cual (los paquetes y lo hecho a mano NO se reescalan).
uso (desde la raiz del repo): python herramientas/escalado/escalar_finales.py V561 [--saltar=P131] 
Entrada: trabajo/videos/<V>/TOMAS_APROBADAS/<V>_Pnnn.mp4. Salida: trabajo/videos/<V>/FINAL_FINAL_1080/<V>_Pnnn.mp4 + ESCALADO_LOG.txt. Reanudable: salta lo que ya existe."""
import shutil
import subprocess
import sys
from pathlib import Path

V = sys.argv[1]
op = lambda n, d: next((a.split("=", 1)[1] for a in sys.argv if a.startswith(n + "=")), d)
MODELO = op("--modelo", "2xNomosUni_span_multijpg_ldl.safetensors")
SALTAR = set(x for x in op("--saltar", "").split(",") if x)
R = Path("trabajo/videos") / V
OUT = R / "FINAL_FINAL_1080"
OUT.mkdir(exist_ok=True)
LOG = OUT / "ESCALADO_LOG.txt"
for f in sorted((R / "TOMAS_APROBADAS").glob("*.mp4")):
    pl = f.stem.split("_")[-1]
    dst = OUT / f.name
    if pl in SALTAR or dst.exists():
        continue
    w = int(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width", "-of", "csv=p=0", str(f)]).decode().strip())
    if w >= 1080:
        shutil.copy2(f, dst)
        msg = f"{pl} copiada (ya 1080)"
    else:
        r = subprocess.run([sys.executable, "herramientas/escalado/escalador_portable/escalar.py", str(f), "-o", str(dst)], capture_output=True, text=True)
        msg = f"{pl} " + ((r.stdout or "").strip().splitlines() or ["?"])[-1] if dst.exists() else f"{pl} FALLO {(r.stdout + r.stderr)[-200:]}"
    print(msg, flush=True)
    with open(LOG, "a", encoding="utf-8") as g:
        g.write(msg + "\n")
print("FIN")
