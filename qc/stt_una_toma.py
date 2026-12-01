"""STT de UNA toma (ElevenLabs scribe_v1, espanol) contra el texto esperado; escribe el resultado en un txt.
uso (desde la raiz del repo): python herramientas/qc/stt_una_toma.py <toma.mp4> "<texto esperado>" <salida.txt>
Imprime en el txt: lo oido, palabras que faltan y que sobran, duracion y fin de la ultima palabra. La clave sale de ELEVENLABS_API_KEY (entorno de Windows), nunca se imprime."""
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

mp4, esperado, salida = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
if esperado.startswith("@"):  # "@ruta.txt": el texto esperado se lee de un fichero (evita comillas y acentos en la linea de comandos)
    esperado = Path(esperado[1:]).read_text(encoding="utf-8-sig").strip()
K = os.environ.get("ELEVENLABS_API_KEY") or subprocess.check_output(["powershell.exe", "-c", '[Environment]::GetEnvironmentVariable("ELEVENLABS_API_KEY","User")']).decode().strip()
tmp = mp4.with_suffix(".stt.mp3")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp4), "-vn", "-ac", "1", "-ar", "16000", str(tmp)], check=True)
r = subprocess.run(["curl", "-s", "-X", "POST", "https://api.elevenlabs.io/v1/speech-to-text", "-H", "xi-api-key: " + K, "-F", "model_id=scribe_v1", "-F", "language_code=spa", "-F", "file=@" + str(tmp)], capture_output=True, text=True)
tmp.unlink(missing_ok=True)
j = json.loads(r.stdout)


def norm(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", re.sub(r"\([^)]*\)", " ", s)).split()


a, b = norm(esperado), norm(j.get("text", ""))
ws = [w for w in j.get("words", []) if w.get("type") == "word"]
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)]).decode())
salida.write_text(f"esperado: {esperado}\noido: {j.get('text', '')}\nfaltan: {[w for w in a if w not in b]}\nsobran: {[w for w in b if w not in a]}\ndur: {dur:.2f}s fin_ultima_palabra: {ws[-1]['end'] if ws else 0}\n", encoding="utf-8")
