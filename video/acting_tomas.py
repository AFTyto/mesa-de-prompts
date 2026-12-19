"""Gemini (ve el video con audio) describe el ACTING del original en cada toma del plan.
Uso (desde la carpeta del proyecto): python ../../../../herramientas/video/acting_tomas.py [T01 T02 ...]
Entradas: TAKES/vo/plan_tomas.json (k, ini, fin), REF/<Vxx>_Reference.mp4 (el unico *_Reference.mp4 de REF/). Salida: QC/acting_<k>.md.
Clave GEMINI_API_KEY del .env del repo (no se imprime)."""
import sys, json, base64, subprocess, re, requests, pathlib
root = pathlib.Path(__file__).resolve().parents[2]
key = re.search(r'^GEMINI_API_KEY\s*=\s*(.+?)\s*$', (root/'.env').read_text(encoding='utf8'), re.M).group(1).strip('"\'')
plan = {p['k']: p for p in json.load(open('TAKES/vo/plan_tomas.json', encoding='utf8'))}
ref = next(pathlib.Path('REF').glob('*_Reference.mp4'))
pathlib.Path('QC').mkdir(exist_ok=True)
Q = ("Eres un director de actores. Mira este fragmento de un anuncio grabado con el movil (una mujer sola habla a camara sosteniendo un paquete) y describe SU ACTING con el mayor detalle, "
     "en orden cronologico y por frases (di la frase que dice con sus palabras, o su inicio). Para cada frase: hacia donde mira y cuando cambia la mirada, que hace cada mano (cual, que gesto, si mueve o baja el paquete, a que altura lo lleva), "
     "cabeza, cejas, boca, hombros, postura, cuanto se mueve o se acerca a camara, respiraciones, risas y CUALQUIER SONIDO QUE NO SEA PALABRA. "
     "Describe tambien la voz: tono, volumen, ritmo, emocion, donde acentua. Indica si el encuadre de camara se mantiene fijo o se mueve. "
     "Lo que pasa en los primeros 0,5 s y en los ultimos 0,5 s (pose y donde esta el paquete). No inventes: si algo no se ve o no se oye, dilo. Responde en espanol, en lista corta por frase.")
for k in (sys.argv[1:] or list(plan)):
    p = plan[k]; seg = pathlib.Path('QC/_seg_%s.mp4' % k)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', str(p['ini']), '-t', str(p['fin'] - p['ini']), '-i', str(ref), '-vf', 'scale=360:-2', '-c:v', 'libx264', '-crf', '28', '-c:a', 'aac', '-b:a', '96k', str(seg)], check=True)
    b = base64.b64encode(seg.read_bytes()).decode()
    body = {'contents': [{'parts': [{'inline_data': {'mime_type': 'video/mp4', 'data': b}}, {'text': Q}]}]}
    j = requests.post('https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent?key=' + key, json=body, timeout=300).json()
    try: t = j['candidates'][0]['content']['parts'][-1]['text']
    except Exception: t = json.dumps(j)[:800]
    pathlib.Path('QC/acting_%s.md' % k).write_text('# %s (original %.2f-%.2f s)\n\n%s\n' % (k, p['ini'], p['fin'], t), encoding='utf8')
    print(k, 'listo', j.get('usageMetadata', {}).get('promptTokenCount'), j.get('usageMetadata', {}).get('candidatesTokenCount'))
