"""Extrae el audio de cada toma de VO de Omni (VOICE/VO_OMNI/Lnn_omni.mp4) a un wav suelto, listo para importar en Premiere.
uso (desde la raiz del repo): python herramientas/premiere/extraer_vo_audio.py V561
Salida: trabajo/videos/<V>/VOICE/VO_OMNI_AUDIO/<V>_Lnn_VO.wav (48 kHz, 16 bit, estereo) y VOICE/VO_OMNI_AUDIO/duraciones.json {Lnn: segundos}.
No toca los mp4 originales."""
import json
import subprocess
import sys
from pathlib import Path

V = sys.argv[1]
R = Path("trabajo/videos") / V / "VOICE"
OUT = R / "VO_OMNI_AUDIO"
OUT.mkdir(exist_ok=True)
dur = {}
for f in sorted((R / "VO_OMNI").glob("L*_omni.mp4")):
    n = f.stem.split("_")[0]
    o = OUT / f"{V}_{n}_VO.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(o)], check=True)
    dur[n] = round(float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(o)]).decode()), 3)
    print(n, dur[n], flush=True)
json.dump(dur, open(OUT / "duraciones.json", "w"), indent=1)
print("FIN", len(dur))
