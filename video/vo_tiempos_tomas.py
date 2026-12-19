"""Mide la cadencia del habla de cada toma (ElevenLabs Text to Dialogue) y calcula la duracion del clip Omni.
Uso (desde la raiz del repo): python herramientas/video/vo_tiempos_tomas.py <carpeta_proyecto> <voice_id> [factor] [claves T##...]
Entrada: <carpeta_proyecto>/TAKES/vo/plan_tomas.json = [{"k":"T01","ini":0.0,"fin":6.17,"texto":"..."}, ...]
Salida: <carpeta_proyecto>/TAKES/vo/tiempos_tomas.tsv y mp3 por toma (solo para MEDIR; no van al video).
Duracion = ceil(factor x habla + 0,3), 3-10 s (protocolo V735: factor 0,75). Calibrar el factor con el STT de los clips reales.
La clave se lee del .env del repo; nunca se imprime."""
import sys, re, json, math, pathlib, subprocess, urllib.request
root = pathlib.Path(__file__).resolve().parents[2]
proy = pathlib.Path(sys.argv[1]).resolve(); voice = sys.argv[2]
factor = float(sys.argv[3]) if len(sys.argv) > 3 and re.match(r'^[\d.]+$', sys.argv[3]) else 0.75
solo = [a for a in sys.argv[3:] if re.match(r'^T\d+', a)]
key = re.search(r'^ELEVENLABS_API_KEY\s*=\s*(.+?)\s*$', (root/'.env').read_text(encoding='utf8'), re.M).group(1).strip('"\'')
out = proy/'TAKES'/'vo'; out.mkdir(parents=True, exist_ok=True)
plan = json.load(open(out/'plan_tomas.json', encoding='utf8'))
filas = ['toma\torig_s\ttexto_palabras\thabla_tts_s\tduracion_clip_s\tavisos']
for t in plan:
    if solo and t['k'] not in solo: continue
    body = json.dumps({"inputs": [{"text": t['texto'], "voice_id": voice}], "model_id": "eleven_v4", "settings": {"stability": 0.5, "similarity_boost": 0.75}, "seed": 12345}).encode()
    req = urllib.request.Request("https://api.elevenlabs.io/v1/text-to-dialogue?output_format=mp3_44100_128", data=body, headers={"xi-api-key": key, "Content-Type": "application/json"})
    raw = out/f"{t['k']}_med.mp3"; raw.write_bytes(urllib.request.urlopen(req, timeout=300).read())
    trim = out/f"{t['k']}_med_trim.wav"
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(raw),'-af','silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse',str(trim)], check=True)
    L = float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(trim)]).decode().strip())
    d = math.ceil(factor*L + 0.3); av = []
    if d > 10: av.append('>10 s: partir en dos'); d = 10
    if d < 3: d = 3
    filas.append(f"{t['k']}\t{t['fin']-t['ini']:.1f}\t{len(t['texto'].split())}\t{L:.2f}\t{d}\t{' '.join(av)}")
    print(filas[-1])
(out/'tiempos_tomas.tsv').write_text('\n'.join(filas)+'\n', encoding='utf8')
