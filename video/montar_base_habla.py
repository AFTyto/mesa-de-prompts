"""Monta la base de un talking head hecho con clips de Flow/Omni (uno por tramo del guion).

Uso (raiz del repo creative; clave ELEVENLABS_API_KEY en .env):
  python herramientas/video/montar_base_habla.py <carpeta_clips> <salida.mp4> clipA.mp4 clipB.mp4 ...
Por cada clip: STT para saber donde empieza y acaba la voz, recorta cabeza y cola de aire
(0,12 s antes de la primera palabra, 0,20 s tras la ultima), iguala el volumen (loudnorm) y
concatena sin tocar el audio. Guarda <salida>.cortes.json (inicio de cada clip en el montaje) y
mide el salto de imagen en cada union (diferencia media 0-255 entre ultimo y primer fotograma).
Salida 720x1280 a 24 fps (la de Omni): es un borrador de comprobacion, no el final.
"""
import re, sys, json, uuid, subprocess, pathlib, urllib.request, os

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

def dur(f):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)]))

def main():
    carpeta, salida, *clips = sys.argv[1:]
    carpeta = pathlib.Path(carpeta); salida = pathlib.Path(salida)
    tmp = salida.parent / (salida.stem + '_tmp'); tmp.mkdir(exist_ok=True)
    k = key(); cache = tmp / 'stt.json'
    C = json.load(open(cache)) if cache.exists() else {}
    piezas = []; cortes = []; t = 0.0
    for i, c in enumerate(clips):
        if c not in C:
            w = [x for x in stt(carpeta / c, k)['words'] if x['type'] == 'word']
            C[c] = [w[0]['start'], w[-1]['end']]
            json.dump(C, open(cache, 'w'))
        ini = max(0.0, C[c][0] - 0.12); fin = min(dur(carpeta / c), C[c][1] + 0.20)
        out = tmp / f'{i:02d}.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{ini:.3f}', '-i', str(carpeta / c), '-t', f'{fin-ini:.3f}',
                        '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-c:v', 'libx264', '-crf', '14', '-preset', 'medium',
                        '-pix_fmt', 'yuv420p', '-r', '24', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', str(out)], check=True)
        d = dur(out); cortes.append({'clip': c, 'inicio': round(t, 3), 'dur': round(d, 3)}); t += d; piezas.append(out)
    lst = tmp / 'lista.txt'
    lst.write_text(''.join(f"file '{p.as_posix()}'\n" for p in piezas), encoding='utf-8')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(salida)], check=True)
    json.dump(cortes, open(str(salida) + '.cortes.json', 'w'), ensure_ascii=False, indent=1)
    # salto de imagen en cada union
    from PIL import Image, ImageChops, ImageStat
    saltos = []
    for a, b in zip(piezas, piezas[1:]):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-sseof', '-0.1', '-i', str(a), '-update', '1', '-frames:v', '1', str(tmp / 'a.png')], check=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(b), '-update', '1', '-frames:v', '1', str(tmp / 'b.png')], check=True)
        A = Image.open(tmp / 'a.png').convert('L').resize((180, 320)); B = Image.open(tmp / 'b.png').convert('L').resize((180, 320))
        saltos.append(round(ImageStat.Stat(ImageChops.difference(A, B)).mean[0], 1))
    print(f'Montaje: {salida}  duracion {t:.1f}s  clips {len(clips)}')
    for c, s in zip(clips[1:], saltos): print(f'  union -> {c}: salto {s}')
main()
