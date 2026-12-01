r"""Une trozos de audio de varios clips en un solo fichero (p. ej. una referencia de voz para ElevenLabs).
Uso (desde trabajo/videos/<Vxx>/):
  python <repo>\herramientas\audio\unir_trozos.py SALIDA_SIN_EXTENSION "TAKES/T08_v2.mp4:0.70-1.90" "TAKES/T09_v2.mp4:0.48-2.10" ... [--pausa 0.2]
Cada trozo es  ruta:inicio-fin  (segundos). Salida: <SALIDA>.wav (44,1 kHz mono, sin comprimir) y <SALIDA>.mp3 (192 kb/s); entre trozos se mete una pausa corta
(--pausa, 0,2 s por defecto) con fundido de 15 ms en cada corte para que no suene a clic. Imprime la duracion total. Los tiempos de palabra salen de palabras_toma.py."""
import subprocess
import sys
from pathlib import Path

args = [a for a in sys.argv[1:]]
pausa = 0.2
if "--pausa" in args:
    i = args.index("--pausa")
    pausa = float(args[i + 1])
    del args[i:i + 2]
salida, trozos = args[0], args[1:]
cmd = ["ffmpeg", "-y", "-v", "error"]
filtros, etiquetas = [], []
for k, t in enumerate(trozos):
    ruta, rango = t.rsplit(":", 1)
    a, b = (float(x) for x in rango.split("-"))
    cmd += ["-i", ruta]
    filtros.append(f"[{k}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=44100,aformat=channel_layouts=mono,afade=t=in:d=0.015,afade=t=out:st={max(b - a - 0.015, 0):.3f}:d=0.015[a{k}]")
    etiquetas.append(f"[a{k}]")
    if k < len(trozos) - 1 and pausa > 0:
        filtros.append(f"anullsrc=r=44100:cl=mono,atrim=0:{pausa}[s{k}]")
        etiquetas.append(f"[s{k}]")
filtros.append("".join(etiquetas) + f"concat=n={len(etiquetas)}:v=0:a=1[out]")
Path(salida).parent.mkdir(parents=True, exist_ok=True)
subprocess.run(cmd + ["-filter_complex", ";".join(filtros), "-map", "[out]", "-ar", "44100", "-ac", "1", salida + ".wav"], check=True)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", salida + ".wav", "-b:a", "192k", salida + ".mp3"], check=True)
d = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", salida + ".wav"]).decode().strip()
print(f"OK {salida}.wav / .mp3  duracion {float(d):.2f} s")
