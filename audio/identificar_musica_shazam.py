"""Identifica con Shazam la cancion de un audio (normalmente musica.wav de separar_musica.py).
uso: python herramientas/audio/identificar_musica_shazam.py <audio> [--paso=15] [--dur=12]
Corta tramos de --dur s cada --paso s, sube cada uno a Shazam (sale audio a un servicio externo) y escribe
"segundo | titulo - artista" por tramo. Si todos dan lo mismo, esa es la cancion de la referencia.
Requisito: ffmpeg y shazamio (python -m pip install --user shazamio). Pasale la musica ya separada
(herramientas/audio/separar_musica.py); con voces encima falla mas."""
import asyncio
import subprocess
import sys
import tempfile
from pathlib import Path

from shazamio import Shazam

src = Path(sys.argv[1])
arg = lambda n, d: float(next((a.split("=", 1)[1] for a in sys.argv if a.startswith(f"--{n}=")), d))
paso, dur = arg("paso", 15), arg("dur", 12)
total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)],
                             capture_output=True, text=True, check=True).stdout.strip())


async def main():
    sh, tmp = Shazam(), Path(tempfile.mkdtemp())
    s = 5.0
    while s + dur <= total:
        o = tmp / f"m{int(s)}.mp3"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(s), "-t", str(dur), "-i", str(src), "-ac", "1", "-ar", "44100",
                        "-af", "volume=12dB", str(o)], check=True)
        try:
            t = (await sh.recognize(str(o))).get("track")
            print(f"{int(s):4d} s | " + (f"{t['title']} - {t['subtitle']}" if t else "sin resultado"), flush=True)
        except Exception as e:
            print(f"{int(s):4d} s | error {str(e)[:80]}", flush=True)
        s += paso


asyncio.run(main())
