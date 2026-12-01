"""Cambia la VOZ de una toma de Omni con el Voice Changer de ElevenLabs (speech to speech) conservando el tiempo y la entonacion, asi que el labial sigue coincidiendo.
uso (desde la raiz del repo): python cambiar_voz.py <toma.mp4> <salida_carpeta> alias=voice_id [alias=voice_id ...] [--sin-quitar-ruido]
  Extrae el audio de la toma, lo pasa por cada voz y vuelve a pegarlo al video original (video copiado sin recodificar). Genera <carpeta>/<toma>_<alias>.mp4 y <alias>.mp3.
  La clave se lee de ELEVENLABS_API_KEY (variable de entorno). Coste: unos 1000 creditos por minuto de audio (por voz)."""
import os
import subprocess
import sys
from pathlib import Path

args = [a for a in sys.argv[1:] if not a.startswith("--")]
toma, carpeta = Path(args[0]), Path(args[1])
voces = dict(a.split("=", 1) for a in args[2:])
quitar = "false" if "--sin-quitar-ruido" in sys.argv else "true"
KEY = os.environ["ELEVENLABS_API_KEY"]
carpeta.mkdir(parents=True, exist_ok=True)
wav = carpeta / f"{toma.stem}_original.wav"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(toma), "-vn", "-ac", "1", "-ar", "44100", str(wav)], check=True)
for alias, vid in voces.items():
    mp3 = carpeta / f"{toma.stem}_{alias}.mp3"
    r = subprocess.run(["curl", "-s", "-X", "POST", f"https://api.elevenlabs.io/v1/speech-to-speech/{vid}?output_format=mp3_44100_128", "-H", "xi-api-key: " + KEY,
                        "-F", "model_id=eleven_multilingual_sts_v2", "-F", f"remove_background_noise={quitar}", "-F", f"audio=@{wav}", "-o", str(mp3)], capture_output=True, text=True)
    cab = mp3.read_bytes()[:200]
    if not (cab[:3] == b"ID3" or cab[0:1] == b"\xff"):
        print(alias, "FALLO:", cab.decode("utf-8", "replace")[:200])
        continue
    mp4 = carpeta / f"{toma.stem}_{alias}.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(toma), "-i", str(mp3), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", str(mp4)], check=True)
    print(alias, "OK", mp4)
