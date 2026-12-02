r"""Junta trozos de voz de varias tomas en UN wav de muestra (para clonar una voz con clonar_voz_y_vo.py).

Uso (desde la raiz del repo; rutas relativas al lugar desde donde se lance):
  python herramientas/voz/muestra_voz.py <salida.wav> <clip.mp4>:<ini>-<fin> [<clip.mp4>:<ini>-<fin> ...]
  p. ej.  python herramientas/voz/muestra_voz.py trabajo/videos/V569/VOICE/patricia_ref.wav trabajo/videos/V569/TAKES/T08_v1.mp4:1.7-4.3
Los tiempos salen de las transcripciones por palabra de la mesa (<proyecto>/_mesa_local/stt/V_T##_v#.json: 's' y 'e' de cada palabra).
Cada trozo se corta con 0,1 s de margen, se pasa a mono 44,1 kHz y se unen con 0,25 s de silencio. No toca nada de las tomas.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

if len(sys.argv) < 3:
    raise SystemExit(__doc__)
salida = Path(sys.argv[1])
salida.parent.mkdir(parents=True, exist_ok=True)
tmp = Path(tempfile.mkdtemp())
lista = []
for i, arg in enumerate(sys.argv[2:]):
    ruta, rango = arg.rsplit(":", 1)
    ini, fin = (float(x) for x in rango.split("-"))
    ini = max(0.0, ini - 0.1)
    w = tmp / f"t{i:02d}.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(ini), "-t", str(fin + 0.1 - ini), "-i", ruta, "-vn", "-ac", "1", "-ar", "44100", str(w)], check=True)
    lista.append(w)
sil = tmp / "sil.wav"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "0.25", str(sil)], check=True)
txt = tmp / "lista.txt"
filas = []
for w in lista:
    filas += [f"file '{w.as_posix()}'", f"file '{sil.as_posix()}'"]
txt.write_text("\n".join(filas), encoding="utf-8")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(txt), "-c:a", "pcm_s16le", str(salida)], check=True)
dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(salida)], capture_output=True, text=True).stdout.strip()
print("OK", salida, dur[:5], "s")
