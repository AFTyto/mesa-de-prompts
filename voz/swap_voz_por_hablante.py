r"""Cambia la VOZ de cada hablante de una toma (Voice Changer de ElevenLabs, speech-to-speech), tramo a tramo.
Sirve para tomas de Seedance hechas a mano donde la voz no coincide con la del personaje, tambien cuando hablan DOS personajes en la misma toma.

Uso (desde la raiz del repo):
  python herramientas/voz/swap_voz_por_hablante.py <toma.mov|mp4> <salida.mov|mp4> --voz alias=voice_id [--voz ...] --tramo alias:ini-fin [--tramo ...] [--sin-quitar-ruido]
  p. ej.  ... T37.mov T37_voz.mov --voz hector=XXXX --voz patricia=YYYY --tramo hector:5.3-5.8 --tramo patricia:7.4-8.9
Los tramos (segundos) se sacan de la transcripcion por palabra de la mesa (<proyecto>/_mesa_local/stt/V_T##_v#.json) afinados con silencedetect.
Cada tramo se corta con unos ms de margen, se convierte con la voz de su alias y se coloca en su sitio; el audio ORIGINAL se silencia solo durante esos
tramos (el resto, ambiente incluido, se conserva). El video se copia SIN recodificar. Coste: unos 1000 creditos por minuto de audio convertido.
La clave se lee de ELEVENLABS_API_KEY (entorno de usuario de Windows); nunca se imprime.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def clave():
    k = os.environ.get("ELEVENLABS_API_KEY")
    if not k:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as h:
            k = winreg.QueryValueEx(h, "ELEVENLABS_API_KEY")[0]
    return k


args = sys.argv[1:]
pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--voz", "--tramo"))]
voces = {}
tramos = []
for i, a in enumerate(args):
    if a == "--voz":
        k, v = args[i + 1].split("=", 1)
        voces[k] = v
    if a == "--tramo":
        al, rg = args[i + 1].split(":", 1)
        ini, fin = (float(x) for x in rg.split("-"))
        tramos.append((al, ini, fin))
if len(pos) != 2 or not voces or not tramos:
    raise SystemExit(__doc__)
toma, salida = Path(pos[0]), Path(pos[1])
quitar = "false" if "--sin-quitar-ruido" in args else "true"
KEY = clave()
MARGEN_A, MARGEN_D = 0.08, 0.12
tmp = Path(tempfile.mkdtemp())
convertidos = []
for n, (al, ini, fin) in enumerate(tramos):
    a, b = max(0.0, ini - MARGEN_A), fin + MARGEN_D
    wav = tmp / f"in{n}.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", str(toma), "-vn", "-ac", "1", "-ar", "44100", str(wav)], check=True)
    mp3 = tmp / f"out{n}.mp3"
    subprocess.run(["curl", "-s", "-X", "POST", f"https://api.elevenlabs.io/v1/speech-to-speech/{voces[al]}?output_format=mp3_44100_128", "-H", "xi-api-key: " + KEY,
                    "-F", "model_id=eleven_multilingual_sts_v2", "-F", f"remove_background_noise={quitar}", "-F", f"audio=@{wav}", "-o", str(mp3)], capture_output=True, text=True)
    cab = mp3.read_bytes()[:200]
    if not (cab[:3] == b"ID3" or cab[0:1] == b"\xff"):
        raise SystemExit(f"FALLO en el tramo {al} {ini}-{fin}: {cab.decode('utf-8', 'replace')[:200]}")
    convertidos.append((n, a, b, mp3))
    print("OK tramo", al, f"{ini}-{fin}", flush=True)

filtros = []
mute = ",".join(f"volume=0:enable='between(t,{a:.3f},{b:.3f})'" for _, a, b, _ in convertidos)
filtros.append(f"[0:a]{mute}[base]")
for k, (n, a, b, mp3) in enumerate(convertidos, start=1):
    ms = int(round(a * 1000))
    filtros.append(f"[{k}:a]aresample=44100,adelay={ms}|{ms}[v{k}]")
ents = "[base]" + "".join(f"[v{k}]" for k in range(1, len(convertidos) + 1))
filtros.append(f"{ents}amix=inputs={len(convertidos) + 1}:normalize=0:duration=first[a]")
cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(toma)]
for _, _, _, mp3 in convertidos:
    cmd += ["-i", str(mp3)]
cmd += ["-filter_complex", ";".join(filtros), "-map", "0:v", "-map", "[a]", "-c:v", "copy"]
cmd += ["-c:a", "pcm_s16le"] if salida.suffix.lower() == ".mov" else ["-c:a", "aac", "-b:a", "192k"]
cmd += [str(salida)]
subprocess.run(cmd, check=True)
print("LISTO", salida)
