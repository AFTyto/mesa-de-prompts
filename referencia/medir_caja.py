"""Mide la GEOMETRÍA EXACTA de una caja de rótulo quemada en un fotograma (caja clara con texto oscuro, o caja de color con texto claro).

Para qué sirve: `referencia/medir_rotulos_original.py` dice DÓNDE están los rótulos del original y su alto aproximado.
Este va a un fotograma concreto y saca el rectángulo exacto de cada caja (bordes, radio de esquina, relleno interior
entre el borde de la caja y las letras, alto de línea, alto de mayúscula, color de caja y de texto). Con esos números se
ajustan `video/subs_cajas_mov.py` y las tarjetas (`--alto-caja`, `--radio`, `--relleno`, `--tam`, `--cy`).

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>/herramientas/referencia/medir_caja.py STILLS/refs_rotulos/T03_10.png
    python .../medir_caja.py STILLS/refs_rotulos/T04_10.png --banda 0.50,0.75     # solo la franja donde está la caja
    python .../medir_caja.py STILLS/refs_rotulos/T01_30.png --tipo oscuro          # caja de COLOR con texto CLARO (la roja)
Salida: por caja: bbox, w x h, radio, rellenos, líneas de texto detectadas y colores. Coste: 0 $.
Nota: trabaja sobre los píxeles del propio fotograma. Para pasarlos a 1080x1920 multiplique por 1080/ancho.
"""
import argparse, collections

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("frame")
ap.add_argument("--banda", default="0.30,0.98", help="franja vertical de búsqueda (fracción de la altura)")
ap.add_argument("--tipo", choices=["clara", "oscuro"], default="clara",
                help="clara = caja blanca con texto negro (lo normal); oscuro = caja de color con texto claro")
ap.add_argument("--min-area", type=int, default=4000, help="área mínima en px para considerar una caja")
A = ap.parse_args()

im = Image.open(A.frame).convert("RGB")
W, H = im.size
px = im.load()
print("%s  %dx%d" % (A.frame, W, H))

if A.tipo == "clara":
    def fondo(p):
        return p[0] >= 225 and p[1] >= 225 and p[2] >= 225
else:
    def fondo(p):
        return p[0] >= 150 and p[1] <= 70 and p[2] <= 70


def comp(x0, y0, seen):
    """componente conexo (4-vecindad) de píxeles de fondo, con límites de la caja."""
    st = [(x0, y0)]
    seen.add((x0, y0))
    xs, ys = [x0], [y0]
    while st:
        x, y = st.pop()
        xs.append(x); ys.append(y)
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if nx < 0 or ny < 0 or nx >= W or ny >= H or (nx, ny) in seen:
                continue
            if nx < x0 - 900 or nx > x0 + 900 or ny < y0 - 400 or ny > y0 + 400:
                continue
            if fondo(px[nx, ny]):
                seen.add((nx, ny))
                st.append((nx, ny))
    if len(xs) < A.min_area:
        return None
    x0_, x1_ = min(xs), max(xs)
    y0_, y1_ = min(ys), max(ys)
    return dict(x0=x0_, x1=x1_, y0=y0_, y1=y1_, area=len(xs), px=px, mask=seen)


seen = set()
cajas = []
y0b, y1b = int(H * float(A.banda.split(",")[0])), int(H * float(A.banda.split(",")[1]))
for y in range(y0b, y1b, 3):
    for x in range(0, W, 3):
        if (x, y) in seen or not fondo(px[x, y]):
            continue
        c = comp(x, y, seen)
        if c:
            cajas.append(c)

for n, c in enumerate(sorted(cajas, key=lambda k: k["y0"]), 1):
    x0, x1, y0, y1 = c["x0"], c["x1"], c["y0"], c["y1"]
    bw, bh = x1 - x0 + 1, y1 - y0 + 1
    # radio de esquina: en la fila superior, cuánto entra el borde desde el ancho pleno
    full = None
    radio = 0
    for dy in range(0, min(bh, 40)):
        row = [x for x in range(x0, x1 + 1) if (x, y0 + dy) in c["mask"]]
        if not row:
            continue
        w_row = max(row) - min(row) + 1
        if full is None or w_row > full:
            if full is not None:
                radio = dy
            full = w_row
    # texto dentro: píxeles que NO son fondo de caja
    # texto = píxeles FUERTES contrarios a la caja (con el borde antialiased no se miden líneas)
    def texto(p):
        if A.tipo == "clara":
            return p[0] < 110 and p[1] < 110 and p[2] < 110
        return p[0] > 205 and p[1] > 205 and p[2] > 205

    txt = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1, 1) if texto(px[x, y])]
    cols = collections.Counter()
    for x, y in txt:
        p = px[x, y]
        cols[(p[0] // 48 * 48, p[1] // 48 * 48, p[2] // 48 * 48)] += 1
    caja_col = collections.Counter()
    for y in range(y0, y1 + 1, 3):
        for x in range(x0, x1 + 1, 3):
            if (x, y) in c["mask"]:
                caja_col[px[x, y]] += 1
    out = dict(
        caja="#%d" % n, bbox=(x0, y0, x1, y1), tam="%dx%d" % (bw, bh),
        cy=round((y0 + bh / 2.0) / H, 4), cx=round((x0 + bw / 2.0) / W, 4), radio=radio,
        color_caja=caja_col.most_common(1)[0][0] if caja_col else None,
        color_texto=cols.most_common(2) if cols else None,
        area=len(txt),
    )
    if txt:
        tx0, tx1, ty0, ty1 = min(t[0] for t in txt), max(t[0] for t in txt), min(t[1] for t in txt), max(t[1] for t in txt)
        out["texto_bbox"] = (tx0, ty0, tx1, ty1)
        out["alto_texto"] = ty1 - ty0 + 1
        out["relleno"] = dict(izq=tx0 - x0, der=x1 - tx1, arr=ty0 - y0, abaj=y1 - ty1)
        # líneas de texto: grupos de filas separados >4 px
        rows = sorted({t[1] for t in txt})
        grupos, cur = [], [rows[0]]
        for i in range(1, len(rows)):
            if rows[i] - rows[i - 1] > 4:
                grupos.append(cur)
                cur = []
            cur.append(rows[i])
        grupos.append(cur)
        out["lineas"] = []
        for gp in grupos:
            rws = [t for t in txt if t[1] in gp]
            out["lineas"].append(dict(y=(gp[0], gp[-1]), alto=gp[-1] - gp[0] + 1,
                                      x=(min(t[0] for t in rws), max(t[0] for t in rws))))
        if len(out["lineas"]) > 1:
            a, b = out["lineas"][0], out["lineas"][1]
            out["paso_entre_lineas"] = b["y"][0] - a["y"][0]
        # radio de esquina por perfil de filas (borde superior)
        prof = []
        for dy in range(0, min(bh, 26)):
            row = [x for x in range(x0, x1 + 1) if (x, y0 + dy) in c["mask"]]
            prof.append((max(row) - min(row) + 1) if row else 0)
        out["perfil_filas_sup"] = prof
    print(out)
print("cajas detectadas:", len(cajas))
