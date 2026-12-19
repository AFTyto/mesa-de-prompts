"""Busca qué fuente de este PC reproduce un rótulo QUEMADO del original (mide el rótulo y puntúa candidatos).

Para qué sirve: antes de clonar los gráficos de un anuncio hay que saber con qué letra está hecho el original (tamaño y
familia). Con el TEXTO del rótulo (se lee del `.srt` del original o lo da el usuario) y un fotograma donde aparece, este
script mide la tinta real del rótulo (ancho y alto de cada línea) y prueba las fuentes instaladas buscando la que da las
mismas medidas **No se adivina**: si el texto no es el que hay en la imagen, el resultado es basura: se comprueba
mirando el fotograma.

Mide solo tinta de alto contraste: para subtítulos en caja blanca usa `--tipo oscuro` (tinta oscura sobre caja clara) y
para tarjetas de color `--tipo claro` (tinta clara sobre relleno de color). La banda (`--banda ini,fin` en tanto por
ciento de la altura) acota dónde buscar, igual que `referencia/medir_caja.py`.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>/herramientas/referencia/encaja_fuente.py STILLS/refs_rotulos/T01_50.png \
        --banda 0.10,0.24 --tipo claro --texto "Wives try this for the" --texto2 "hardest woodies"
    python .../encaja_fuente.py STILLS/refs_rotulos/T06_50.png --banda 0.72,0.85 --tipo oscuro \
        --texto "lo que dice el subtitulo" [--texto2 "segunda linea"] [--escalado-a 1080]
Salida: ranking de fuentes con el tamaño que encaja y su error. 0 $. No escribe ningún fichero.
Nota: un rótulo con emoji o con las dos líneas de tamaños distintos engaña al marcador: se mira el fotograma y, si hace
falta, se encaja línea a línea con --texto / --texto2 por separado."""
import argparse, pathlib
from PIL import Image, ImageFont

AP = argparse.ArgumentParser()
AP.add_argument("frame")
AP.add_argument("--banda", required=True, help="ini,fin en tanto por ciento de la ALTURA")
AP.add_argument("--x", help="x0,x1 en px: recorta también en ancho (la caja del rótulo). Sin esto, el fondo claro de"
                            " la escena cuenta como tinta y el resultado es basura")
AP.add_argument("--tipo", choices=["oscuro", "claro"], default="oscuro",
                help="oscuro = tinta oscura sobre caja clara; claro = tinta clara sobre caja de color")
AP.add_argument("--texto", required=True)
AP.add_argument("--texto2")
AP.add_argument("--por-palabra", dest="por_palabra", action="store_true",
                help="puntúa el patrón de anchos palabra a palabra (es lo que de verdad identifica la fuente)")
AP.add_argument("--fuentes", default="arialbd.ttf,Nunito-Bold.ttf,Nunito-ExtraBold.ttf,Quicksand-Bold.ttf,"
                                      "WorkSans-Bold.ttf,Montserrat-Bold.ttf,Montserrat-ExtraBold.ttf,"
                                      "ArchivoNarrow-Bold.ttf,Poppins-SemiBold.ttf,Lato-Bold.ttf")
AP.add_argument("--fuente-dir", default="C:/Windows/Fonts/")
AP.add_argument("--escalado-a", type=float, default=1080.0, help="ancho al que se renderiza el clon (para dar el tam)")
A = AP.parse_args()

im = Image.open(A.frame).convert("RGB")
W, H = im.size
y0, y1 = int(float(A.banda.split(",")[0]) * H), int(float(A.banda.split(",")[1]) * H)
X0, X1 = (int(A.x.split(",")[0]), int(A.x.split(",")[1])) if A.x else (0, W)
px = im.load()
if A.tipo == "oscuro":
    tinta = lambda x, y: max(px[x, y]) < 90
else:
    tinta = lambda x, y: min(px[x, y]) > 200

bandas = []
for y in range(y0, y1):
    xs = [x for x in range(X0, X1) if tinta(x, y)]
    bandas.append((len(xs), min(xs) if xs else -1, max(xs) if xs else -1))
grupos = []
for y, (n, a, b) in enumerate(bandas):
    if n < 8:
        continue
    if grupos and y - grupos[-1][-1] <= 6:
        grupos[-1].append(y)
    else:
        grupos.append([y])
med = []
for g in grupos:
    xs = [bandas[y][1] for y in g] + [bandas[y][2] for y in g]
    med.append(dict(y0=g[0], y1=g[-1], alto=g[-1] - g[0] + 1, ancho=max(xs) - min(xs) + 1))
if len(grupos) > 1:
    med[0]["paso"] = grupos[1][0] - grupos[0][0]
print("%s %dx%d banda %s: %d lineas de tinta" % (A.frame, W, H, A.banda, len(med)))
for m in med:
    print("   alto=%d ancho=%d y=%d..%d%s" % (m["alto"], m["ancho"], m["y0"], m["y1"],
                                               (" paso=%d" % m["paso"]) if "paso" in m else ""))
# por palabra: separa la tinta de cada línea en palabras (huecos de >= 4 px) y mide cada una.
# Es lo que de verdad distingue una fuente: el PATRÓN de anchos, no el ancho total.
palabras_medidas = []
for g, m in zip(grupos, med):
    run = []
    for x in range(X0, X1):
        ok = any(tinta(x, y) for y in range(y0 + g[0], y0 + g[1] + 1))
        run.append(ok)
    words, s = [], None
    gaps = 0
    for x, ok in enumerate(run):
        if ok:
            if s is None:
                s = x
            gaps = 0
        else:
            if s is not None:
                gaps += 1
                if gaps >= 4:
                    words.append((s, x - gaps, x - gaps - s + 1))
                    s, gaps = None, 0
    if s is not None:
        e = max(x for x in range(s, X1) if run[x])
        words.append((s, e, e - s + 1))
    palabras_medidas.append(words)

textos = [A.texto] + ([A.texto2] if A.texto2 else [])
if len(med) < len(textos):
    raise SystemExit("El fotograma tiene %d líneas de tinta y has dado %d textos: revisa la banda o el texto."
                     % (len(med), len(textos)))
objetivos = [(med[i]["ancho"], med[i]["alto"]) for i in range(len(textos))]
print("objetivo: " + " | ".join("%s -> %dx%d" % (t, a, h) for t, (a, h) in zip(textos, objetivos)))
uso_palabras = A.por_palabra
if uso_palabras:
    for i, t in enumerate(textos):
        ws = [w for w in t.split() if w.strip()]
        print("  linea %d: %d palabras medidas -> %s" % (i + 1, len(palabras_medidas[i]),
                                                          [w[2] for w in palabras_medidas[i]]))
        if len(palabras_medidas[i]) != len(ws):
            print("    AVISO: la línea medida tiene %d palabras y el texto dado %d. El marcador por palabra no vale"
                  " para esa línea (emoji, marcas de agua o texto mal transcrito)."
                  % (len(palabras_medidas[i]), len(ws)))
            uso_palabras = False

res = []
for f in A.fuentes.split(","):
    p = A.fuente_dir + f.strip()
    if not pathlib.Path(p).is_file():
        print("  (no está %s)" % f)
        continue
    best = None
    for tam in range(14, 110):
        fo = ImageFont.truetype(p, tam)
        err, datos = 0.0, []
        for li, t in enumerate(textos):
            a, h = objetivos[li]
            l, t0, r, b = fo.getbbox(t)
            w, hh = r - l, b - t0
            if uso_palabras:
                for w_med, palabra in zip(palabras_medidas[li], [x for x in t.split() if x.strip()]):
                    err += abs(fo.getlength(palabra) - w_med[2]) / max(w_med[2], 1)
            err += abs(w - a) / a * 0.5 + abs(hh - h) / h * 0.5
            datos.append((w, hh))
        if best is None or err < best[0]:
            best = (err, tam, datos)
    err, tam, datos = best
    res.append((err, f, tam, datos))
res.sort()
k = A.escalado_a / W
print("\nRanking (menor error = más cerca). tam = tamaño en el fotograma medido; tam@%d = para renderizar al ancho %d:"
      % (A.escalado_a, A.escalado_a))
print("criterio: %s" % ("PATRON DE ANCHOS POR PALABRA + total" if uso_palabras else "ancho y alto de cada linea"))
for err, f, tam, datos in res:
    print("  %-24s err=%.4f tam=%2d -> tam@%d=%.0f | " % (f, err, tam, A.escalado_a, tam * k)
          + " ".join("%dx%d" % d for d in datos))
