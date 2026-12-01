"""Hoja de contactos de una comparativa side by side + resumen de ratios del manifest (clips que van mucho mas rapido o lento que su pareja).
uso (desde la raiz del repo): python herramientas/comparativa/hoja_comparativa.py <carpeta_comparativa> <V> [--n=12] [--cols=3]
Salida en la carpeta: <V>_hoja.png (n fotogramas repartidos por el video unido) y <V>_resumen.txt (clips con ratio fuera de 0,7-1,4 y duracion de cada lado)."""
import json
import subprocess
import sys
from pathlib import Path

carp, V = Path(sys.argv[1]), sys.argv[2]
op = lambda n, d: next((int(a.split("=", 1)[1]) for a in sys.argv if a.startswith(n + "=")), d)
N, COLS = op("--n", 12), op("--cols", 3)
vid = carp / f"{V}_comparacion.mp4"
d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(vid)]).decode())
filas = -(-N // COLS)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(vid), "-vf", f"fps={N / d:.5f},scale=540:-2,tile={COLS}x{filas}", "-frames:v", "1", str(carp / f"{V}_hoja.png")], check=True)
m = json.loads((carp / f"{V}_manifest.json").read_text(encoding="utf-8"))
cl = m["clips"]
raros = [c for c in cl if c["ratio"] and (c["ratio"] < 0.7 or c["ratio"] > 1.4)]
lin = [f"{len(cl)} clips | duracion del video unido {d:.1f}s", f"clips con ratio fuera de 0,7-1,4: {len(raros)}"]
lin += [f"clip {c['clip']:3d} | original {c['ref'][0]:.1f}-{c['ref'][1]:.1f}s ({c['ref_dur']:.2f}s) | final {c['fin'][0]:.1f}-{c['fin'][1]:.1f}s ({c['fin_dur']:.2f}s) | x{c['ratio']:.2f}" for c in raros]
(carp / f"{V}_resumen.txt").write_text("\n".join(lin), encoding="utf-8")
print("\n".join(lin[:2]))
