"""Renderiza los ROTULOS de un clon (subtítulos en caja y tarjetas de color) en un .mov ProRes 4444 con ALFA, con el estilo MEDIDO en su original.

Para qué sirve: cuando el vídeo se ha generado de cero (tomas limpias, sin rótulos quemados), los subtítulos y los
gráficos se ponen encima como una capa transparente: se sueltan en el segundo 0 sobre una pista de arriba y no tocan el
montaje. El estilo NO se inventa: se mide en el original con `referencia/medir_rotulos_original.py` y
`referencia/medir_caja.py`, y esos números se pasan aquí. En otro anuncio hay que volver a medirlos.

Qué hace cada item del plan:
  sub      caja de subtítulo: UN rectángulo redondeado por subtítulo, que abraza sus 1-2 líneas de texto (como el
           original), centrada en --cx y a la altura --cy del propio item (el original baja y sube según dónde esté el
           producto o la cara). Texto con puntuación y en el tamaño del guion.
  tarjeta  tarjeta de headline (la roja de apertura): rectángulo de color con texto claro, tamaño y posición fijos.
Ambos aparecen y desaparecen EN SECO en su ini/fin (sin fundido), como el original. Los cambios de cue nunca caen en
un hueco: los corta `premiere/cortar_por_cortes.py` contra los cortes de la secuencia.

Uso (desde trabajo/videos/<Vxx>/):
  python <repo>/herramientas/video/rotulos_ref_mov.py --plan subs/rotulos_plan.json --dur 56.2083 --salida subs/V28_subs.mov
  python .../rotulos_ref_mov.py --calibra "Don't buy him these gummies." --objetivo-ancho 891 --fuentes arialbd.ttf,montserrat-bold.ttf
        (busca el tamaño de letra que da el ancho medido en el original; 0 $, no escribe nada)
Estilo por defecto = V28 / UltimaPeak (medido 18 dic sobre su referencia 720x1280, pasado a 1080x1920 x1,5): Arial Bold
60, paso 91,5, caja blanca 99 px de alto por línea + 30 de relleno, radio 21, texto negro, ancho máximo de caja 945.
Coste: 0 $ (CPU). Salida: .mov 1080x1920 a --fps, alpha, lista para Premiere.
"""
import sys as _s, pathlib as _pl
_s.path.insert(0, str(_pl.Path(__file__).resolve().parents[1] / '_comun'))
from salida_segura import libre as _libre
import argparse, json, pathlib, subprocess, tempfile

from PIL import Image, ImageDraw, ImageFont

AP = argparse.ArgumentParser()
AP.add_argument("--plan", help="JSON: {items:[...]} con items tipo 'sub' o 'tarjeta'")
AP.add_argument("--salida")
AP.add_argument("--dur", type=float, help="segundos del .mov (la duración de la secuencia)")
AP.add_argument("--fps", type=float, default=25)
AP.add_argument("--ancho", type=int, default=1080)
AP.add_argument("--alto", type=int, default=1920)
AP.add_argument("--fuente", default="C:/Windows/Fonts/arialbd.ttf")
AP.add_argument("--tam", type=float, default=60.0, help="tamaño de letra (px en el lienzo de salida)")
AP.add_argument("--paso", type=float, default=91.5, help="distancia entre líneas")
AP.add_argument("--relleno", type=float, default=21.0, help="hueco entre el borde de la caja y el texto")
AP.add_argument("--relleno-v", type=float, default=21.0, help="igual para arriba/abajo (los planes pueden dar otro)")
AP.add_argument("--radio", type=float, default=21.0, help="radio de esquina de la caja")
AP.add_argument("--maxw-caja", dest="maxw", type=float, default=945.0, help="ancho máximo de caja")
AP.add_argument("--caja", default="255,255,255", help="color de relleno de la caja")
AP.add_argument("--color-texto", dest="color_texto", default="0,0,0")
AP.add_argument("--opacidad-caja", type=float, default=1.0)
AP.add_argument("--calibra")
AP.add_argument("--objetivo-ancho", type=float, default=0)
AP.add_argument("--fuentes", default="arialbd.ttf,montserrat-bold.ttf,archivo-narrow-bold.ttf")
A = AP.parse_args()


def rgb(s, alfa=255):
    v = [int(x) for x in str(s).split(",")]
    return tuple(v + ([alfa] if len(v) == 3 else []))


def calibra():
    """tamaño de letra que reproduce el ancho medido de una línea del original"""
    objetivo = A.objetivo_ancho or 800
    for f in A.fuentes.split(","):
        p = "C:/Windows/Fonts/" + f.strip()
        if not pathlib.Path(p).is_file():
            print("  no está %s" % f)
            continue
        best = None
        for tam in range(30, 90):
            fo = ImageFont.truetype(p, tam)
            w = fo.getlength(A.calibra)
            if best is None or abs(w - objetivo) < abs(best[1] - objetivo):
                best = (tam, w)
        print("%-26s tam=%2d ancho=%.1f (objetivo %.1f, falta %.1f)"
              % (f, best[0], best[1], objetivo, objetivo - best[1]))


if A.calibra:
    calibra()
    raise SystemExit(0)

if not A.plan or not A.salida or not A.dur:
    raise SystemExit("hacen falta --plan, --salida y --dur (o usa --calibra)")

plan = json.loads(pathlib.Path(A.plan).read_text(encoding="utf-8-sig"))
FONT = ImageFont.truetype(A.fuente, int(round(A.tam)))
CAJA, TEXTO = rgb(A.caja, int(255 * A.opacidad_caja)), rgb(A.color_texto)
items = []
for it in plan["items"]:
    fo = ImageFont.truetype(it.get("fuente") or A.fuente, int(round(it.get("tam") or A.tam))) if (it.get("tam") or it.get("fuente")) else FONT
    lineas = it.get("lineas") or [it.get("texto", "")]
    widths = [fo.getlength(t) for t in lineas]
    asc, desc = fo.getmetrics()
    tw = max(widths)
    th = len(lineas) * A.paso
    caja_w = tw + 2 * (it.get("relleno") if it.get("relleno") is not None else A.relleno)
    caja_h = th + 2 * (it.get("relleno-v") if it.get("relleno-v") is not None else A.relleno_v)
    cx = it.get("cx", 0.5) * A.ancho
    cy = it["cy"] * A.alto
    # la caja no se sale del cuadro
    x0 = min(max(0.0, cx - caja_w / 2.0), A.ancho - caja_w)
    y0 = cy - caja_h / 2.0
    img = Image.new("RGBA", (int(round(caja_w)), int(round(caja_h))), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, int(round(caja_w)) - 1, int(round(caja_h)) - 1],
                       radius=int(it.get("radio") if it.get("radio") is not None else A.radio),
                       fill=rgb(it.get("caja") if it.get("caja") else A.caja,
                                int(255 * (it.get("opacidad-caja") if it.get("opacidad-caja") is not None else A.opacidad_caja))))
    alinea = it.get("alinea", "centro")
    for i, t in enumerate(lineas):
        x = (caja_w - widths[i]) / 2.0 if alinea == "centro" else (it.get("relleno", A.relleno) if alinea == "izq" else caja_w - widths[i] - it.get("relleno", A.relleno))
        y = (it.get("relleno-v") if it.get("relleno-v") is not None else A.relleno_v) + i * A.paso - 4
        d.text((x, y), t, font=fo, fill=rgb(it.get("color-texto") if it.get("color-texto") else A.color_texto))
    items.append(dict(tipo=it.get("tipo", "sub"), ini=float(it["ini"]), fin=float(it["fin"]),
                      img=img, x=int(round(x0)), y=int(round(y0)), cx=cx, cy=cy, w=caja_w, h=caja_h,
                      texto=" / ".join(lineas)))
    print(" %-8s %7.3f -> %7.3f cy=%.4f caja=%dx%d | %s" % (it.get("tipo", "sub"), float(it["ini"]), float(it["fin"]),
                                                             it["cy"], caja_w, caja_h, " / ".join(lineas)))
    if caja_w > A.maxw:
        print("   AVISO: caja de %.0f px, por encima del máximo %.0f. Parte el texto en dos líneas o baja --tam." % (caja_w, A.maxw))

salida = _libre(pathlib.Path(A.salida))
tmp = pathlib.Path(tempfile.mkdtemp(prefix="rotulos_"))
total = int(round(A.dur * A.fps))
BLANCO = Image.new("RGBA", (A.ancho, A.alto), (0, 0, 0, 0))
CONCAT = tmp / "concat.txt"
rate = 1000.0 / A.fps


def pts(t):
    # ffmpeg redondea los pts hacia abajo: +10 ms para que el cambio caiga EN su fotograma, nunca uno antes
    return int((t * 1000.0 + 10.0) // rate)


bloques = []
cortes = sorted({v for it in items for v in (pts(it["ini"]), pts(it["fin"]))} | {0, total})
for a, b in zip(cortes, cortes[1:]):
    if b <= a:
        continue
    lienzo = BLANCO.copy()
    for it in items:
        if pts(it["ini"]) <= a and b <= pts(it["fin"]):
            lienzo.paste(it["img"], (it["x"], it["y"]), it["img"])
    n = b - a
    p = tmp / ("b%05d.png" % a)
    lienzo.save(p)
    bloques.append((p, n))
CONCAT.write_text("".join("file '%s'\nduration %d\n" % (p, n) for p, n in bloques)
                  + "file '%s'\nduration 1\n" % bloques[-1][1], encoding="utf-8")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(CONCAT),
                "-r", str(A.fps), "-vf", "format=yuva444p10le", "-c:v", "prores_ks", "-profile:v", "4",
                "-pix_fmt", "yuva444p10le", "-vendor", "apl0", "-frames:v", str(total), str(salida)], check=True)
d = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                    "stream=width,height,r_frame_rate,nb_frames,pix_fmt", "-of", "default=nw=1", str(salida)],
                   capture_output=True, text=True).stdout.replace("\n", " ")
print("mov: %s | %s | items: %d" % (salida, d, len(items)))
