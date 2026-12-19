"""QC de clips de habla (Flow/Omni) contra el guion con ElevenLabs STT.

Uso (desde la raiz del repo creative, clave ELEVENLABS_API_KEY en .env):
  python herramientas/video/qc_clips_stt.py <PROMPTS_FLOW.txt> <carpeta_clips> <prefijo> 4 5 6 7
Lee de cada bloque '==== CLIP NN' las frases entre comillas (She says, in Spanish: "...") y
busca <carpeta_clips>/<prefijo>_C<NN>_v1.mp4 (opcion --v 2 para otra version). Imprime texto
oido, palabras que faltan/sobran, inicio y fin de voz y reposo final. Los numeros los normaliza
el STT ("3:00 a.m."): se escuchan a mano.
"""
import re, sys, json, uuid, difflib, urllib.request, subprocess, pathlib

def key():
    return re.search(r'^ELEVENLABS_API_KEY=(.*)$', open('.env', encoding='utf-8').read(), re.M).group(1).strip().strip('"')

def stt(path, k):
    d = open(path, 'rb').read(); b = uuid.uuid4().hex
    body = (f'--{b}\r\nContent-Disposition: form-data; name="model_id"\r\n\r\nscribe_v1\r\n--{b}\r\n'
            f'Content-Disposition: form-data; name="language_code"\r\n\r\nspa\r\n--{b}\r\n'
            f'Content-Disposition: form-data; name="file"; filename="c.mp4"\r\nContent-Type: video/mp4\r\n\r\n').encode() + d + f'\r\n--{b}--\r\n'.encode()
    r = urllib.request.Request('https://api.elevenlabs.io/v1/speech-to-text', body,
                               {'xi-api-key': k, 'Content-Type': 'multipart/form-data; boundary=' + b})
    return json.load(urllib.request.urlopen(r, timeout=180))

norm = lambda t: re.sub(r'[^\wáéíóúñü]+', ' ', t.lower()).split()

def main():
    txt, carpeta, pref, *nums = sys.argv[1:]
    import os; ver = int(os.environ.get('QC_VER', '1'))
    t = open(txt, encoding='utf-8-sig').read().replace('\r\n', '\n')
    k = key()
    for n in map(int, nums):
        blk = t.split(f'==== CLIP {n:02d}')[1].split('==== CLIP')[0]
        esp = ' '.join(re.findall(r'in Spanish: "(.*?)" Her mouth', blk))
        f = pathlib.Path(carpeta) / f'{pref}_C{n:02d}_v{ver}.mp4'
        j = stt(f, k)
        ws = [w for w in j['words'] if w['type'] == 'word']
        dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)]))
        a, b = norm(esp), norm(j['text'])
        sm = difflib.SequenceMatcher(None, a, b)
        dif = [(op, ' '.join(a[i1:i2]), ' '.join(b[j1:j2])) for op, i1, i2, j1, j2 in sm.get_opcodes() if op != 'equal']
        print(f'CLIP {n:02d} voz {ws[0]["start"]:.2f}-{ws[-1]["end"]:.2f} de {dur:.2f}s (reposo {dur-ws[-1]["end"]:.2f}s) igual={sm.ratio():.3f}')
        print('  oido:', j['text'])
        for d in dif: print('  DIF', d)

main()
