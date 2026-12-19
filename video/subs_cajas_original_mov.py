"""Subtítulos en CAJA con el estilo MEDIDO en el original, en un .mov ProRes 4444 con alfa de toda la secuencia.

Para qué sirve: cuando el vídeo se ha generado de cero (tomas limpias, sin rótulos quemados que tapar), los subtítulos se
ponen como capa transparente encima del montaje: se suelta en el segundo 0 sobre una pista de arriba y no se toca la
secuencia. El estilo no se inventa: se mide en la referencia con `referencia/medir_rotulos_original.py` (dónde están las
cajas y su `cy`) y `referencia/medir_caja.py` (caja, rellenos, radio, paso) y esos números se pasan aquí. **Si el
original es otro, se vuelve a medir**: los defaults de este fichero son los medidos en V28 (UltimaPeak).

Estilo por defecto (18 dic, sobre V28_Reference.mp4 720x1280 pasado a 1080x1920 x1,5): Arial Bold 60 —calibrado:
reproduce el ancho de línea del original dentro de 2,5 px—, texto negro, caja blanca radio 10, relleno lateral 22,
vertical 20, paso 88,5. **UNA caja por LÍNEA**, ajustada a su propio ancho y pegada a la otra: así las hace el original.
Cada cue va a la `cy` de su corte (el original sube y baja la caja según dónde estén la cara y el producto).

Ajusta (no opcional): los tiempos salen de `premiere/cuerpos_desde_transcripcion.py`. Aquí se comprueba: ningún bloque
pasa de `--maxw-caja` y ninguno se sale del cuadro.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>/herramientas/video/subs_cajas_original_mov.py --cues subs/V28_USA_ANTON_cues.json \
        --dur 56.2083 --fps 24 --salida subs/V28_USA_ANTON_SUBS.mov
    # prueba de estilo: un PNG con UNA línea, para medirlo con `referencia/medir_caja.py` y compararlo al píxel
    python .../subs_cajas_original_mov.py --png work/prueba.png --cy 0.5324 --texto "No le compres estas cápsulas."
Salida: .mov 1080x1920 al fps dado, ProRes 4444 con alfa (o un PNG con --png). Coste: 0 $ (CPU)."""
import sys as _s, pathlib as _pl
_s.path.insert(0, str(_pl.Path(__file__).resolve().parents[1] / '_comun'))
from salida_segura import libre as _libre
import argparse, json, pathlib, subprocess, tempfile

from PIL import Image, ImageDraw, ImageFont

AP = argparse.ArgumentParser()
AP.add_argument("--cues", help="JSON de premiere/cuerpos_desde_transcripcion.py (id, ini, fin, cy, lines)")
AP.add_argument("--salida")
AP.add_argument("--dur", type=float, help="segundos de la secuencia (longitud del .mov)")
AP.add_argument("--fps", type=float, default=24.0)
AP.add_argument("--ancho", type=int, default=1080)
AP.add_argument("--alto", type=int, default=1920)
AP.add_argument("--fuente", default="C:/Windows/Fonts/arialbd.ttf")
AP.add_argument("--tam", type=int, default=60)
AP.add_argument("--paso", type=float, default=88.5, help="distancia entre el arranque de una línea y la siguiente")
AP.add_argument("--relleno", type=float, default=22.0, help="hueco izquierda/derecha entre el borde de la caja y la letra")
AP.add_argument("--relleno-v", dest="relleno_v", type=float, default=20.0)
AP.add_argument("--radio", type=float, default=10.0)
AP.add_argument("--maxw-caja", dest="maxw", type=float, default=945.0, help="ancho máximo de un bloque")
AP.add_argument("--caja", default="255,255,255")
AP.add_argument("--color-texto", dest="color_texto", default="0,0,0")
AP.add_argument("--cx", type=float, default=0.5)
AP.add_argument("--cy", type=float, default=0.78, help="con --png: altura del centro de la caja")
AP.add_argument("--png", help="saca UN PNG transparente con --texto, en vez del .mov")
AP.add_argument("--texto", default="")
A = AP.parse_args()

FONT = ImageFont.truetype(A.fuente, A.tam)
CAJA = tuple(int(x) for x in A.caja.split(",")) + (255,)
TEXTO = tuple(int(x) for x in A.color_texto.split(",")) + (255,)


def caja_linea(linea):
    """caja ajustada a la tinta real de UNA línea (como el original: cada línea, su caja)"""
    l, t, r, b = FONT.getbbox(linea)
    w, h = (r - l) + 2 * A.relleno, (b - t) + 2 * A.relleno_v
    img = Image.new("RGBA", (int(round(w)), int(round(h))), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, int(round(w)) - 1, int(round(h)) - 1], radius=int(A.radio), fill=CAJA)
    d.text((-l + A.relleno, -t + A.relleno_v), linea, font=FONT, fill=TEXTO)
    return img, w, h


def bloque(lineas):
    """las cajas de las líneas, pegadas y centradas. Devuelve (imagen, alto del bloque)"""
    trozos = [caja_linea(l) for l in lineas]
    maxh, maxw = max(t[2] for t in trozos), max(t[1] for t in trozos)
    alto = int(round(A.paso * (len(lineas) - 1) + maxh))
    lienzo = Image.new("RGBA", (int(round(maxw)), alto), (0, 0, 0, 0))
    for i, (img, w, h) in enumerate(trozos):
        lienzo.alpha_composite(img, (int(round((maxw - w) / 2.0)), int(round(A.paso * i + (maxh - h) / 2.0))))
    return lienzo, alto


if A.png:
    im, alto = bloque([A.texto])
    lienzo = Image.new("RGBA", (A.ancho, A.alto), (0, 0, 0, 0))
    lienzo.alpha_composite(im, (int(A.cx * A.ancho - im.width / 2.0), int(A.cy * A.alto - alto / 2.0)))
    p = pathlib.Path(A.png)
    p.parent.mkdir(parents=True, exist_ok=True)
    lienzo.save(p)
    print("png: %s | caja %dx%d en cx=%.4f cy=%.4f" % (p, im.width, im.height, A.cx, A.cy))
    raise SystemExit(0)

if not A.cues or not A.salida or not A.dur:
    raise SystemExit("hacen falta --cues, --salida y --dur (o usa --png)")

doc = json.loads(pathlib.Path(A.cues).read_text(encoding="utf-8-sig"))
fps = float(doc.get("fps") or A.fps)
total = int(round(A.dur * fps))

bloques, avisos = {}, 0
for cu in doc["cues"]:
    lineas = cu["lines"]
    if not lineas:
        continue
    im, alto = bloque(lineas)
    bloques[cu["id"]] = (im, alto, float(cu["cy"]))
    x0 = int(A.cx * A.ancho - im.width / 2.0)
    y0 = int(float(cu["cy"]) * A.alto - alto / 2.0)
    print(" cue %2d %-4s %7.3f -> %7.3f cy=%.4f caja %dx%d en y=%d | %s"
          % (cu["id"], cu.get("cut", ""), cu["ini"], cu["fin"], cu["cy"], im.width, alto, y0, " // ".join(lineas)))
    if im.width > A.maxw:
        avisos += 1
        print("    AVISO: bloque de %.0f px, por encima del máximo %.0f. Parte el texto en dos líneas o baja --tam."
              % (im.width, A.maxw))
    if x0 < 0 or x0 + im.width > A.ancho or y0 < 0 or y0 + alto > A.alto:
        avisos += 1
        print("    AVISO: el bloque se sale del cuadro (x=%d..%d, y=%d..%d)." % (x0, x0 + im.width, y0, y0 + alto))
if avisos:
    print("AVISOS de caja: %d" % avisos)

# ENSAMBLADO: un PNG por cue (lienzo completo, transparente fuera de su caja) + cadena de `overlay` con
# enable='between(t,ini,fin)'. ANTES se ensamblaba con el demuxer `concat` y sus `duration`: con tramos
# numerosos (un subtítulo por frase) salía un .mov con los frames justos pero TODO transparente — pasó con
# V28, y el concat no avisaba. El grafo de overlays se comprueba fotograma a fotograma.
tmp = pathlib.Path(tempfile.mkdtemp(prefix="cajas_"))
activos = [cu for cu in doc["cues"] if cu["id"] in bloques]
cmd = ["ffmpeg", "-v", "error", "-y"]
for n, cu in enumerate(activos, start=1):
    im, alto, cyv = bloques[cu["id"]]
    lienzo = Image.new("RGBA", (A.ancho, A.alto), (0, 0, 0, 0))
    lienzo.alpha_composite(im, (int(A.cx * A.ancho - im.width / 2.0), int(cyv * A.alto - alto / 2.0)))
    p = tmp / ("c%03d.png" % cu["id"])
    lienzo.save(p)
    cmd += ["-loop", "1", "-framerate", "%g" % fps, "-t", "%.4f" % max(0.05, cu["fin"] - cu["ini"]), "-i", str(p)]
fc = ["color=c=black@0.0:s=%dx%d:r=%g:d=%.4f,format=yuva444p10le[base]"
      % (A.ancho, A.alto, fps, A.dur)]
prev = "base"
for n, cu in enumerate(activos, start=1):
    fc.append("[%d:v]format=yuva444p10le[i%d]" % (n - 1, n))
    fc.append("[%s][i%d]overlay=0:0:enable='between(t,%.4f,%.4f)'[l%d]"
              % (prev, n, cu["ini"], cu["fin"], n))
    prev = "l%d" % n
salida = _libre(pathlib.Path(A.salida))
subprocess.run(cmd + ["-filter_complex", ";".join(fc), "-map", "[%s]" % prev,
                      "-r", "%g" % fps, "-frames:v", str(total),
                      "-c:v", "prores_ks", "-profile:v", "4", "-pix_fmt", "yuva444p10le",
                      "-vendor", "apl0", str(salida)], check=True)
d = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                    "stream=width,height,r_frame_rate,nb_frames,pix_fmt", "-of", "default=nw=1", str(salida)],
                   capture_output=True, text=True).stdout.replace("\n", " ")
print("mov: %s | %s | cues: %d | subtítulos: %d"
      % (salida, d, len(bloques), sum(len(c["lines"]) for c in doc["cues"])))
