r"""Quita ruido y voces de fondo del audio de un clip (ElevenLabs Voice Isolator) y lo vuelve a pegar SIN tocar el vídeo (-c:v copy).
Uso (desde trabajo/videos/<Vxx>/):  python <repo>\herramientas\audio\aislar_voz.py TOMAS\OMNI\A_v3.mp4 [--salida TOMAS\OMNI\A_v3_limpio.mp4]
Por defecto escribe <clip>_limpio.mp4 al lado; el original no se toca. Deja el wav aislado junto al clip (<clip>_voz.wav).
Envia el audio del clip a ElevenLabs (cuesta creditos de la cuenta, por minuto de audio). La clave ELEVENLABS_API_KEY se lee del entorno o de la
variable de usuario de Windows; nunca se imprime."""
import os
import pathlib
import subprocess
import sys
import urllib.request
import uuid

args = [a for a in sys.argv[1:] if not a.startswith("--")]
clip = pathlib.Path(args[0])
salida = pathlib.Path(sys.argv[sys.argv.index("--salida") + 1]) if "--salida" in sys.argv else clip.with_name(clip.stem + "_limpio.mp4")
key = os.environ.get("ELEVENLABS_API_KEY")
if not key:
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
        key = winreg.QueryValueEx(k, "ELEVENLABS_API_KEY")[0]

entrada = clip.with_name(clip.stem + "_audio_orig.wav")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-vn", "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(entrada)], check=True)
datos = entrada.read_bytes()
b = uuid.uuid4().hex
cuerpo = (f"--{b}\r\nContent-Disposition: form-data; name=\"audio\"; filename=\"audio.wav\"\r\nContent-Type: audio/wav\r\n\r\n").encode() + datos + f"\r\n--{b}--\r\n".encode()
req = urllib.request.Request("https://api.elevenlabs.io/v1/audio-isolation", data=cuerpo, method="POST",
                             headers={"xi-api-key": key, "Content-Type": f"multipart/form-data; boundary={b}"})
with urllib.request.urlopen(req, timeout=300) as r:
    voz = r.read()
raw = clip.with_name(clip.stem + "_voz.raw")
raw.write_bytes(voz)
wav = clip.with_name(clip.stem + "_voz.wav")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(wav)], check=True)
raw.unlink()
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", str(salida)], check=True)
entrada.unlink()
print("ok", salida)
