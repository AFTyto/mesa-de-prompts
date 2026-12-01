"""QC de voz de todas las tomas: ElevenLabs Speech-to-Text (scribe_v1, espanol) contra la frase esperada (TOMAS/<plano>.expect.txt).
uso (desde la raiz del repo): python herramientas/qc/qc_stt_tomas.py V561 [--tomas=TOMAS_APROBADAS] [--prefijo=V561_] [--hilos=4]
Por toma: transcripcion, palabras que faltan, palabras de mas (parloteo inventado), y margen al final (duracion de la toma - fin de la ultima palabra).
Los numeros en cifras, los nombres mal oidos y las diferencias de formato son 'fuzz': se marcan para escuchar, no para rehacer (regla del skill drama-ad-machine).
Salida: trabajo/videos/<V>/QC/qc_stt.json y qc_stt.txt. La clave sale de ELEVENLABS_API_KEY (entorno de Windows), nunca se imprime."""
import json
import os
import re
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

V = sys.argv[1]
op = lambda n, d: next((a.split("=", 1)[1] for a in sys.argv if a.startswith(n + "=")), d)
R = Path("trabajo/videos") / V
TOM = R / op("--tomas", "TOMAS_APROBADAS")
PREF = op("--prefijo", V + "_")
OUT = R / "QC"
OUT.mkdir(exist_ok=True)
K = os.environ.get("ELEVENLABS_API_KEY") or subprocess.check_output(["powershell.exe", "-c", '[Environment]::GetEnvironmentVariable("ELEVENLABS_API_KEY","User")']).decode().strip()
NUM = {"1": "uno", "2": "dos", "3": "tres", "20": "veinte", "95": "noventa y cinco", "99": "noventa y nueve", "48": "cuarenta y ocho", "10": "diez", "40": "cuarenta", "30": "treinta"}


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(NUM.get(w, w) for w in s.split())


def dur(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)]).decode())


def una(f):
    pl = f.stem.replace(PREF, "")
    exp_f = R / "TOMAS" / f"{pl}.expect.txt"
    esperado = exp_f.read_text(encoding="utf-8-sig").strip() if exp_f.exists() else ""
    tmp = OUT / f"_{pl}.mp3"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(f), "-vn", "-ac", "1", "-ar", "16000", str(tmp)])
    if not tmp.exists() or tmp.stat().st_size < 2000:
        return {"plano": pl, "esperado": esperado, "texto": "", "sin_audio": True}
    r = subprocess.run(["curl", "-s", "-X", "POST", "https://api.elevenlabs.io/v1/speech-to-text", "-H", "xi-api-key: " + K, "-F", "model_id=scribe_v1", "-F", "language_code=spa", "-F", "file=@" + str(tmp)], capture_output=True, text=True)
    tmp.unlink(missing_ok=True)
    try:
        j = json.loads(r.stdout)
    except Exception:
        return {"plano": pl, "esperado": esperado, "error": r.stdout[:200]}
    ws = [w for w in j.get("words", []) if w.get("type") == "word"]
    texto = j.get("text", "")
    a, b = norm(esperado).split(), norm(texto).split()
    faltan = [w for w in a if w not in b]
    sobran = [w for w in b if w not in a]
    fin = ws[-1]["end"] if ws else 0
    return {"plano": pl, "esperado": esperado, "texto": texto, "faltan": faltan, "sobran": sobran, "dur": round(dur(f), 2), "fin_habla": round(fin, 2), "margen_final": round(dur(f) - fin, 2)}


files = sorted(TOM.glob("*.mp4"), key=lambda p: p.stem)
with ThreadPoolExecutor(int(op("--hilos", 4))) as ex:
    res = list(ex.map(una, files))
json.dump(res, open(OUT / "qc_stt.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
lin = []
for r in res:
    pl = r["plano"]
    if r.get("error"):
        lin.append(f"{pl} ERROR STT {r['error']}")
        continue
    esp = bool(r["esperado"])
    if esp:
        flag = "OK" if not r["faltan"] and not r["sobran"] else ("FUZZ" if len(r["faltan"]) + len(r["sobran"]) <= 2 else "REVISAR")
        if r.get("margen_final", 9) < 0.3:
            flag += " +CORTADA?"
    else:
        flag = "OK" if not r["sobran"] else ("HABLA_INVENTADA" if len(r["sobran"]) >= 2 else "OK")
    lin.append(f"{pl} {flag} margen={r.get('margen_final')} faltan={r.get('faltan')} sobran={r.get('sobran')} | esp: {r['esperado'][:60]} | oido: {r['texto'][:80]}")
(OUT / "qc_stt.txt").write_text("\n".join(lin), encoding="utf-8")
print("\n".join(l for l in lin if " OK " not in l and not l.endswith("OK")))
print("TOTAL", len(res), "| no OK:", sum(1 for l in lin if " OK " not in l))
