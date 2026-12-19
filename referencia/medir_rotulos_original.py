"""Mide los ROTULOS QUEMAOS de un vídeo de referencia: cajas de subtitulo y tarjetas de color (caja roja de headline).

Para qué sirve: antes de hacer los subtítulos y los gráficos overlay de un redoblaje hay que MEDIR el original
(qué caja usa, de qué color, qué alto, a qué altura del cuadro, con qué color de texto). Con esos números se ajustan
`video/subs_cajas_mov.py`, `video/subs_texto_mov.py` y `video/rotulo_oferta_mov.py`. Si el original es otro, se vuelve
a medir: los defaults de esos scripts son de otros anuncios.

Lee los rótulos sobre fotogramas sacados al 10/30/50/70/90 % de cada corte de `mapa_guion_cortes.json` (o del vídeo
entero si no hay mapa). Detecta bandas de píxeles casi-blancos (cajas claras) y de píxeles rojos saturados (tarjetas
de headline), y reporta su geometría en píxeles del propio vídeo, el centro como % de la altura (es lo que piden los
scripts: `--cy`) y el color dominante del texto dentro de la caja.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>/herramientas/referencia/medir_rotulos_original.py --video CLIPS/orig/T01.mp4 --mapa mapa_guion_cortes.json
    python .../medir_rotulos_original.py --video REF/V28_Reference.mp4 --cortes "0-4.8,4.8-9.77"   # sin mapa
    python .../medir_rotulos_original.py --video CLIPS/orig/T01.mp4 --porc 0.5 --salida-stills STILLS/refs_rotulos
Salida: tabla por fotograma (caja: y0-y1, alto, x0-x1, ancho, centro %, color de texto). Coste: 0 $ (CPU).
"""
import argparse, collections, json, pathlib, subprocess, tempfile

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--video", required=True, help="vídeo de referencia (o un clip de un corte)")
ap.add_argument("--mapa", default=None, help="mapa_guion_cortes.json: usa sus cortes y sus tiempos absolutos")
ap.add_argument("--cortes", default=None, help="sin mapa: 'ini-fin,ini-fin' en segundos del vídeo")
ap.add_argument("--porc", default="0.10,0.30,0.50,0.70,0.90", help="puntos de muestreo dentro de cada corte")
ap.add_argument("--tmp", default=None, help="carpeta de fotogramas (por defecto una temporal)")
ap.add_argument("--salida-stills", default=None, help="deja también aquí los fotogramas medidos")
ap.add_argument("--banda-sub", default="0.42,0.98", help="franja de altura donde buscar cajas de subtitulo")
ap.add_argument("--banda-card", default="0.02,0.60", help="franja donde buscar tarjetas de headline")
ap.add_argument("--umbral-caja", type=float, default=0.10, help="fracción de la mitad de la anchura para considerar fila 'caja'")
A = ap.parse_args()

SR = [float(x) for x in A.porc.split(",")]
SB = tuple(float(x) for x in A.banda_sub.split(","))
SC = tuple(float(x) for x in A.banda_card.split(","))

cuts = []
if A.mapa:
    for c in json.load(open(A.mapa, encoding="utf-8")):
        cuts.append((c["corte"], c["ini"], c["fin"]))
elif A.cortes:
    for i, s in enumerate(A.cortes.split(","), 1):
        a, b = s.split("-")
        cuts.append(("C%02d" % i, float(a), float(b)))
else:
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                              "-of", "default=nw=1:nk=1", A.video], capture_output=True, text=True).stdout.strip())
    cuts.append(("C01", 0.0, d))

tmp = pathlib.Path(A.tmp) if A.tmp else pathlib.Path(tempfile.mkdtemp(prefix="rotulos_"))
tmp.mkdir(exist_ok=True)


def is_white(px, x, y):
    r, g, b = px[x, y][:3]
    return r >= 228 and g >= 228 and b >= 228


def is_red(px, x, y):
    r, g, b = px[x, y][:3]
    return r >= 140 and g <= 90 and b <= 90 and (r - g) >= 70


def bands(px, W, H, y0, y1, pred, frac):
    out, cur = [], []
    for y in range(int(H * y0), int(H * y1)):
        xs = [x for x in range(0, W, 2) if pred(px, x, y)]
        if len(xs) >= frac * (W // 2):
            cur.append((y, xs))
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    res = []
    for b in out:
        ys = [y for y, _ in b]
        xs = [x for _, x in b for x in x]
        if xs:
            res.append(dict(y0=min(ys), y1=max(ys), h=len(ys), x0=min(xs), x1=max(xs)))
    return res


tot = collections.Counter()
for cid, ini, fin in cuts:
    for pct in SR:
        t = ini + (fin - ini) * pct
        p = tmp / ("%s_%02d.png" % (cid, int(pct * 100)))
        subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % t, "-i", A.video,
                        "-frames:v", "1", str(p)], check=True)
        if A.salida_stills:
            d = pathlib.Path(A.salida_stills)
            d.mkdir(parents=True, exist_ok=True)
            (d / p.name).write_bytes(p.read_bytes())
        im = Image.open(p).convert("RGB")
        W, H = im.size
        px = im.load()
        msg = []
        for b in bands(px, W, H, SB[0], SB[1], is_white, A.umbral_caja):
            cnt = collections.Counter()
            for y in range(b["y0"], b["y1"] + 1, 2):
                for x in range(b["x0"], b["x1"] + 1, 3):
                    q = px[x, y]
                    if not is_white(px, x, y):
                        cnt[(q[0] // 40 * 40, q[1] // 40 * 40, q[2] // 40 * 40)] += 1
            txt = cnt.most_common(1)[0][0] if cnt else None
            msg.append("CAJA-CLARA y=%d-%d h=%d x=%d-%d w=%d cy=%.3f texto=%s"
                       % (b["y0"], b["y1"], b["h"], b["x0"], b["x1"], b["x1"] - b["x0"],
                          (b["y0"] + b["h"] / 2.0) / H, txt))
            tot[("caja", b["h"] // 5 * 5)] += 1
        for b in bands(px, W, H, SC[0], SC[1], is_red, 0.08):
            msg.append("TARJETA-ROJA y=%d-%d h=%d x=%d-%d w=%d cy=%.3f"
                       % (b["y0"], b["y1"], b["h"], b["x0"], b["x1"], b["x1"] - b["x0"],
                          (b["y0"] + b["h"] / 2.0) / H))
        print("%s %3d%% t=%.2f | %s" % (cid, int(pct * 100), t, " || ".join(msg) if msg else "sin caja"))
print("\nalto de caja mas frecuente (px del video):", ", ".join("%s x%d" % (k[1], v) for k, v in tot.most_common(6)))
print("fotogramas:", tmp)
