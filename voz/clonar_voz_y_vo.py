"""Clona una voz (ElevenLabs Instant Voice Clone) a partir de muestras de audio y genera una voz en off con acting (eleven_v3).
uso (desde la raiz del repo):
  python herramientas/voz/clonar_voz_y_vo.py clonar  <nombre> <muestra1.mp3> [muestra2.mp3 ...]   -> imprime y guarda el voice_id en <carpeta de la primera muestra>/../voice_id.txt
  python herramientas/voz/clonar_voz_y_vo.py generar <voice_id> <lineas.json> <carpeta_salida> [--tomas=2] [--stability=0.35]
lineas.json = [{"id": "L01", "texto": "Ya habia decidido que no iba.", "emocion": "[sighs] [softly] [tired, resigned]"}, ...]
  La "emocion" son etiquetas de audio de eleven_v3 en corchetes; se antepone al texto. Salida: <id>_t1.mp3, <id>_t2.mp3 ...
La clave se lee de ELEVENLABS_API_KEY (entorno de Windows o variable de entorno); nunca se imprime."""
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path


def clave():
    k = os.environ.get("ELEVENLABS_API_KEY")
    if not k:
        k = subprocess.check_output(["powershell.exe", "-c", '[Environment]::GetEnvironmentVariable("ELEVENLABS_API_KEY","User")']).decode().strip()
    return k


def clonar(nombre, muestras):
    cmd = ["curl", "-s", "-X", "POST", "https://api.elevenlabs.io/v1/voices/add", "-H", "xi-api-key: " + clave(),
           "--form-string", "name=" + nombre, "--form-string", "remove_background_noise=true",
           "--form-string", "description=Voz clonada de muestras de Omni para voz en off con acting"]
    for m in muestras:
        cmd += ["-F", "files=@" + m]
    r = json.loads(subprocess.check_output(cmd).decode())
    print(r)
    vid = r.get("voice_id")
    if vid:
        (Path(muestras[0]).parent.parent / "voice_id.txt").write_text(vid, encoding="utf-8")
    return vid


def generar(voice_id, lineas, salida, tomas=2, stability=0.35):
    Path(salida).mkdir(parents=True, exist_ok=True)
    k = clave()
    for ln in lineas:
        for t in range(1, tomas + 1):
            out = Path(salida) / f"{ln['id']}_t{t}.mp3"
            if out.exists():
                continue
            body = {"text": (ln.get("emocion", "") + " " + ln["texto"]).strip(), "model_id": "eleven_v3",
                    "language_code": "es", "voice_settings": {"stability": stability, "similarity_boost": 0.85, "style": 0.5, "use_speaker_boost": True}}
            req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
                                         data=json.dumps(body).encode(), headers={"xi-api-key": k, "Content-Type": "application/json"})
            try:
                out.write_bytes(urllib.request.urlopen(req, timeout=180).read())
                print("OK", out.name, flush=True)
            except Exception as e:
                print("FALLO", ln["id"], t, getattr(e, "read", lambda: b"")()[:200] or e, flush=True)


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "clonar":
        clonar(a[2], a[3:])
    else:
        op = lambda n, d: next((x.split("=")[1] for x in a if x.startswith(n + "=")), d)
        generar(a[2], json.load(open(a[3], encoding="utf-8")), a[4], int(op("--tomas", 2)), float(op("--stability", 0.35)))
