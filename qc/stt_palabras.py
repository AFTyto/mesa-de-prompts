"""STT con tiempos por palabra (ElevenLabs scribe_v1, espanol) de todos los audios de una carpeta; guarda un JSON {fichero: [{text, start, end}]}.
uso (desde la raiz del repo): python herramientas/qc/stt_palabras.py <carpeta_con_wav_o_mp3> <salida.json>
Los tiempos son del propio fichero (segundos desde su inicio). La clave sale de ELEVENLABS_API_KEY (entorno de Windows), nunca se imprime."""
import json
import os
import subprocess
import sys
from pathlib import Path

carpeta, salida = Path(sys.argv[1]), Path(sys.argv[2])
K = os.environ.get("ELEVENLABS_API_KEY") or subprocess.check_output(["powershell.exe", "-c", '[Environment]::GetEnvironmentVariable("ELEVENLABS_API_KEY","User")']).decode().strip()
res = {}
for f in sorted(list(carpeta.glob("*.wav")) + list(carpeta.glob("*.mp3"))):
    r = subprocess.run(["curl", "-s", "-X", "POST", "https://api.elevenlabs.io/v1/speech-to-text", "-H", "xi-api-key: " + K, "-F", "model_id=scribe_v1", "-F", "language_code=spa", "-F", "timestamps_granularity=word", "-F", "file=@" + str(f)], capture_output=True, text=True)
    try:
        j = json.loads(r.stdout)
        res[f.name] = [{"text": w["text"], "start": w["start"], "end": w["end"]} for w in j.get("words", []) if w.get("type") == "word"]
        print(f.name, len(res[f.name]), "palabras", flush=True)
    except Exception as e:
        res[f.name] = {"error": str(e), "respuesta": r.stdout[:200]}
        print(f.name, "ERROR", flush=True)
salida.parent.mkdir(parents=True, exist_ok=True)
salida.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print("FIN", len(res))
