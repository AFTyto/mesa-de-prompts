r"""Mesa de prompts - MAPA DE PLANOS completo: una fila por corte del original con su fotograma original, su frame aprobado, su tipo,
quien habla y la frase nuestra. Sale de lo que hay en la mesa local (no inventa nada: lo que falta se marca).

Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json, mapa_guion_cortes.json y _mesa_local/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_planos.py --escenas "1-11:Recamara,12-18:Cafeteria,19-63:Gimnasio,64-70:Restaurante"
Escribe MAPA_PLANOS.html (se ve en http://127.0.0.1:8765/MAPA_PLANOS.html con la mesa abierta) y mapa_planos.json.
Miniaturas en _mesa_local/media/thumbs/ (los originales no se tocan).
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import html
import json
import pathlib

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--escenas", default="", help='"1-11:Recamara,12-18:Cafeteria"; si falta se lee _mesa_local/config/escenas.json')
ap.add_argument("--salida", default="MAPA_PLANOS.html")
ap.add_argument("--imagen", action="store_true", help="ademas, una UNICA imagen (MAPA_PLANOS.png y .jpg) con todos los planos, para entregar")
ap.add_argument("--titulo", default="", help="titulo de la imagen; si falta se lee _mesa_local/config/proyecto.json")
ap.add_argument("--ancho", type=int, default=220, help="ancho de cada miniatura en la imagen")
ap.add_argument("--cols", type=int, default=6, help="pares (original | aprobado) por fila en la imagen")
a = ap.parse_args()

raiz = pathlib.Path(".")
media = raiz / "_mesa_local" / "media"
thumbs = media / "thumbs"
thumbs.mkdir(parents=True, exist_ok=True)
cortes = json.load(open("cortes_premiere.json", encoding="utf-8"))
INI = cortes["inicios"]
FIN = INI[1:] + [cortes["fin"]]
mapa = {c["corte"]: c for c in json.load(open("mapa_guion_cortes.json", encoding="utf-8"))}
items = {}
for p in (raiz / "_mesa_local" / "items").glob("*.json"):
    items[p.stem] = json.loads(p.read_text(encoding="utf-8"))
escenas = []
for e in filter(None, a.escenas.split(",")):
    rng, nombre = e.split(":")
    ini, fin = rng.split("-")
    escenas.append((int(ini), int(fin), nombre))
cfg_esc = raiz / "_mesa_local" / "config" / "escenas.json"
if not escenas and cfg_esc.exists():
    escenas = [(e["desde"], e["hasta"], e["nombre"]) for e in json.loads(cfg_esc.read_text(encoding="utf-8")).get("lista", [])]
cfg_proy = raiz / "_mesa_local" / "config" / "proyecto.json"
proyecto = json.loads(cfg_proy.read_text(encoding="utf-8")) if cfg_proy.exists() else {}
titulo_img = a.titulo or proyecto.get("titulo") or pathlib.Path.cwd().name
subtitulo_img = proyecto.get("subtitulo", "")


def escena(n):
    for i, f, nom in escenas:
        if i <= n <= f:
            return nom
    return ""


def local(ruta):
    for base in (media, raiz):
        if (base / ruta).is_file():
            return base / ruta
    return None


def miniatura(src, nombre):
    dst = thumbs / nombre
    if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
        im = Image.open(src).convert("RGB")
        im.thumbnail((360, 640))
        im.save(dst, quality=85)
    return f"thumbs/{nombre}"


filas = []
for n in range(1, len(INI) + 1):
    t = f"T{n:02d}"
    ini, fin = INI[n - 1], FIN[n - 1]
    fila = {"corte": t, "n": n, "ini": round(ini, 1), "fin": round(fin, 1), "dur": round(fin - ini, 1), "escena": escena(n),
            "tipo": "", "estado": "", "frame": None, "frame_full": None, "version": ""}
    orig = local(f"ref/inicio_{t}.jpg") or local(f"STILLS/inicios/{t}.jpg")
    fila["orig_src"] = str(orig) if orig else None
    if orig:
        fila["orig"] = miniatura(orig, f"orig_{t}.jpg")
        fila["orig_full"] = str(orig.relative_to(media if media in orig.parents else raiz)).replace("\\", "/")
    A, B = items.get(f"A_{t}") or items.get(f"S_{t}"), items.get(f"B_{t}")
    aprob = local(f"TOMAS/APROBADAS/{t}.png")
    if A and aprob:
        fila["tipo"] = "Manual (tuyo)" if A.get("manual") else "Personajes"
        fila["estado"] = "aprobado"
        fila["frame_full"] = f"TOMAS/APROBADAS/{t}.png"
        fila["frame_src"] = str(aprob)
        fila["frame"] = miniatura(aprob, f"apr_{t}.jpg")
    elif B:
        modo = B.get("modo", "")
        fila["tipo"] = {"animacion": "Animación (b-roll)", "muda": "Muda de Roxana"}.get(modo, "Toma nueva desde cero" if modo == "desde_cero" else "B-roll")
        rs = [r for r in B.get("resultados", []) if r.get("path")]
        ok = [r for r in rs if r.get("estado") == "aprobado"]
        r = max(ok, key=lambda x: x.get("v", 0)) if ok else (max(rs, key=lambda x: x.get("v", 0)) if rs else None)
        if B.get("manual") and not rs:
            fila["tipo"], fila["estado"] = "Montaje (Drive / tuyo)", "montaje"
        elif r:
            src = local(r["path"])
            fila["estado"] = "aprobado" if ok else "por revisar"
            fila["version"] = f"v{r.get('v')}"
            if src:
                fila["frame_src"] = str(src)
                fila["frame_full"] = r["path"]
                fila["frame"] = miniatura(src, f"b_{t}_v{r.get('v')}.jpg")
    if not fila["estado"]:
        fila["tipo"], fila["estado"] = "Montaje (Drive / tuyo)", "montaje"
    lineas, ingles = [], []
    for f in mapa.get(t, {}).get("frases", []):
        for x in f["nuestro"]:
            if x not in lineas:
                lineas.append(x)
        if f["original"] not in ingles:
            ingles.append(f["original"])
    fila["lineas"], fila["ingles"] = lineas, ingles
    filas.append(fila)

# cortes falsos del original: varios cortes que son un solo plano (config/uniones.json: {"lista":[{"cortes":[44,45],"nota":"..."}]})
cfg_uni = raiz / "_mesa_local" / "config" / "uniones.json"
union_de = {}
if cfg_uni.exists():
    for u in json.loads(cfg_uni.read_text(encoding="utf-8")).get("lista", []):
        for c in u["cortes"][1:]:
            union_de[c] = u["cortes"][0]
for f in filas:
    if f["n"] in union_de:
        f.update({"tipo": f"Mismo plano que T{union_de[f['n']]:02d}", "estado": "unido", "frame": None, "frame_src": None,
                  "frame_full": None, "version": "", "union": union_de[f["n"]]})
json.dump(filas, open("mapa_planos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

cuenta = {}
for f in filas:
    cuenta[f["estado"]] = cuenta.get(f["estado"], 0) + 1
tot = sum(f["dur"] for f in filas)
esc = html.escape


def img(src, full, alt):
    if not src:
        return '<div class="nofr">sin frame</div>'
    return f'<a href="/{esc(full)}" target="_blank" rel="noopener"><img loading="lazy" src="/{esc(src.replace("thumbs/", "thumbs/"))}" alt="{esc(alt)}"></a>'


filas_html, escena_act = [], None
for f in filas:
    if f["escena"] != escena_act:
        escena_act = f["escena"]
        grupo = [x for x in filas if x["escena"] == escena_act]
        filas_html.append(f'<h2>{esc(escena_act or "Sin escena")} <span>{grupo[0]["corte"]}-{grupo[-1]["corte"]} · {sum(x["dur"] for x in grupo):.0f} s</span></h2>')
    lin = "".join(f'<div class="l">{esc(x)}</div>' for x in f["lineas"]) or '<div class="l mute">(sin frase: silencio o ambiente)</div>'
    ing = "".join(f'<div class="en">{esc(x)}</div>' for x in f["ingles"])
    fr = img(f["frame"], f["frame_full"] or "", f["corte"] + " aprobado")
    og = img(f.get("orig"), f.get("orig_full", ""), f["corte"] + " original")
    filas_html.append(
        f'<article class="fila {f["estado"].replace(" ", "-")}"><div class="id"><b>{f["corte"]}</b><span>{f["ini"]:.1f}-{f["fin"]:.1f} s</span><span>{f["dur"]:.1f} s</span></div>'
        f'<figure>{og}<figcaption>Original</figcaption></figure><figure>{fr}<figcaption>{"Frame aprobado " + f["version"] if f["estado"] == "aprobado" else ("Por revisar " + f["version"] if f["estado"] == "por revisar" else ("Mismo plano (corte falso)" if f["estado"] == "unido" else "A elegir en montaje"))}</figcaption></figure>'
        f'<div class="txt"><div class="chips"><i>{esc(f["tipo"])}</i><i class="e">{esc(f["estado"])}</i></div>{lin}{ing}</div></article>')

resumen = " · ".join(f"{v} {k}" for k, v in sorted(cuenta.items()))
doc = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mapa de planos</title><style>
:root{{--bg:#f2f4f0;--s:#fff;--s2:#eaeee9;--ink:#16201c;--mu:#5a6760;--line:#d5dbd3;--ok:#1c7a3e;--okb:#dff1e4;--wa:#9a5200;--wab:#f7e8cf;--man:#4b3fa0;--manb:#e6e2f8}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0f1512;--s:#171f1b;--s2:#1f2924;--ink:#e6ece7;--mu:#97a69d;--line:#2a3630;--ok:#6fd290;--okb:#16301f;--wa:#e8b062;--wab:#352a14;--man:#b9aef5;--manb:#2a2548}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 Inter,system-ui,sans-serif;padding:20px max(16px,3vw) 60px}}
h1{{margin:0 0 4px;font-size:26px}}h2{{margin:28px 0 10px;font-size:19px;border-bottom:1px solid var(--line);padding-bottom:6px}}h2 span{{color:var(--mu);font-weight:400;font-size:14px;margin-left:8px}}
.res{{color:var(--mu);margin-bottom:6px}}
.fila{{display:grid;grid-template-columns:92px 150px 150px minmax(0,1fr);gap:14px;align-items:start;background:var(--s);border:1px solid var(--line);border-radius:12px;padding:10px;margin-bottom:10px}}
.fila.montaje{{background:var(--manb)}}.fila.por-revisar{{background:var(--wab)}}
.id b{{display:block;font-size:20px}}.id span{{display:block;color:var(--mu);font-size:13px}}
figure{{margin:0}}figure img{{width:100%;aspect-ratio:9/16;object-fit:cover;border-radius:8px;display:block;background:var(--s2)}}
figcaption{{font-size:12px;color:var(--mu);margin-top:3px}}.nofr{{aspect-ratio:9/16;border-radius:8px;border:1px dashed var(--line);display:flex;align-items:center;justify-content:center;color:var(--mu);font-size:13px}}
.chips{{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px}}.chips i{{font-style:normal;font-size:12px;background:var(--s2);border-radius:99px;padding:1px 10px;color:var(--mu)}}.chips i.e{{background:var(--okb);color:var(--ok)}}
.montaje .chips i.e{{background:var(--manb);color:var(--man)}}.unido .chips i.e{{background:var(--s2);color:var(--mu)}}.por-revisar .chips i.e{{background:var(--wab);color:var(--wa)}}
.l{{font-size:15px;margin-bottom:3px}}.l.mute{{color:var(--mu)}}.en{{font-size:12.5px;color:var(--mu);font-style:italic}}
@media (max-width:760px){{.fila{{grid-template-columns:70px 1fr 1fr}}.txt{{grid-column:1/-1}}}}
</style></head><body>
<h1>Mapa de planos · {len(filas)} cortes · {tot:.0f} s</h1>
<div class="res">{esc(resumen)}. Pulsa una miniatura para verla completa.</div>
{''.join(filas_html)}
</body></html>"""
pathlib.Path(a.salida).write_text(doc, encoding="utf-8")
print(a.salida, len(filas), "cortes:", resumen)


# ---------------------------------------------------------------- UNA sola imagen con todos los planos
def fuente(tam, negrita=False):
    from PIL import ImageFont
    nombres = (["arialbd.ttf", "segoeuib.ttf", "DejaVuSans-Bold.ttf"] if negrita else ["arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"])
    for n in nombres:
        try:
            return ImageFont.truetype(n, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def envolver(d, texto, f, ancho, max_lineas):
    lineas, cur = [], ""
    for p in texto.split():
        t = (cur + " " + p).strip()
        if d.textlength(t, font=f) <= ancho:
            cur = t
        else:
            lineas.append(cur)
            cur = p
    lineas.append(cur)
    if len(lineas) > max_lineas:
        lineas = lineas[:max_lineas]
        lineas[-1] = lineas[-1].rstrip(" ,.;") + "…"
    return lineas


def dibujar_imagen():
    from PIL import ImageDraw
    W = a.ancho
    H = int(W * 16 / 9)
    GAP, PAD, COLS = 6, 14, a.cols
    CW = 2 * W + GAP
    celda_w = CW + PAD * 2
    TIT_H, TXT_H = 30, 96
    celda_h = TIT_H + H + TXT_H + PAD
    ancho_total = COLS * celda_w + PAD * 2
    secciones = []
    for i, f, nombre in (escenas or [(1, len(filas), "")]):
        secciones.append((nombre, [x for x in filas if i <= x["n"] <= f]))
    alto = 190 + PAD
    for nombre, grupo in secciones:
        alto += 64 + ((len(grupo) + COLS - 1) // COLS) * celda_h + 10
    alto += 60
    BG, INK, MU = (255, 255, 255), (22, 32, 28), (96, 108, 100)
    COL = {"Personajes": (36, 99, 170), "Animación (b-roll)": (28, 122, 62), "Muda de Roxana": (176, 96, 0), "Manual (tuyo)": (75, 63, 160),
           "Montaje (Drive / tuyo)": (110, 110, 110), "Toma nueva desde cero": (0, 128, 128)}
    img = Image.new("RGB", (ancho_total, alto), BG)
    d = ImageDraw.Draw(img)
    f_tit, f_sub, f_sec, f_id, f_t, f_tx, f_tag = fuente(50, True), fuente(24), fuente(30, True), fuente(24, True), fuente(15), fuente(16), fuente(13, True)
    d.text((PAD * 2, 26), titulo_img, font=f_tit, fill=INK)
    dur = sum(x["dur"] for x in filas)
    aprob = sum(1 for x in filas if x["estado"] == "aprobado")
    mont = sum(1 for x in filas if x["estado"] == "montaje")
    uni = sum(1 for x in filas if x["estado"] == "unido")
    d.text((PAD * 2, 92), f"Mapa de planos · {len(filas)} cortes · {dur:.0f} s · {aprob} con frame aprobado"
           + (f" · {mont} a elegir en montaje" if mont else "") + (f" · {uni} unido a otro plano (corte falso del original)" if uni else "")
           + (f" · {subtitulo_img}" if subtitulo_img else ""), font=f_sub, fill=MU)
    d.text((PAD * 2, 130), "En cada plano: a la izquierda el fotograma del original, a la derecha nuestro frame aprobado. Debajo, la frase en español.", font=f_t, fill=MU)
    y = 190
    for nombre, grupo in secciones:
        d.rectangle([PAD, y, ancho_total - PAD, y + 50], fill=(232, 238, 233))
        d.text((PAD + 14, y + 8), f"{nombre or 'Plano'}  ·  {grupo[0]['corte']} a {grupo[-1]['corte']}  ·  {sum(x['dur'] for x in grupo):.0f} s", font=f_sec, fill=INK)
        y += 64
        for k, fila in enumerate(grupo):
            cx = PAD * 2 + (k % COLS) * celda_w
            cy = y + (k // COLS) * celda_h
            d.text((cx, cy), fila["corte"], font=f_id, fill=INK)
            d.text((cx + 62, cy + 6), f"{fila['ini']:.1f}-{fila['fin']:.1f} s · {fila['dur']:.1f} s", font=f_t, fill=MU)
            if fila.get("orig_src"):
                img.paste(Image.open(fila["orig_src"]).convert("RGB").resize((W, H), Image.LANCZOS), (cx, cy + TIT_H))
            if fila.get("frame_src"):
                img.paste(Image.open(fila["frame_src"]).convert("RGB").resize((W, H), Image.LANCZOS), (cx + W + GAP, cy + TIT_H))
            else:
                d.rectangle([cx + W + GAP, cy + TIT_H, cx + CW, cy + TIT_H + H], fill=(236, 236, 240), outline=(190, 190, 200))
                for j, ln in enumerate(["Mismo plano", f"que T{fila['union']:02d}"] if fila["estado"] == "unido" else ["A elegir", "en montaje"]):
                    tw = d.textlength(ln, font=f_id)
                    d.text((cx + W + GAP + (W - tw) / 2, cy + TIT_H + H / 2 - 28 + j * 32), ln, font=f_id, fill=(110, 110, 120))
            ty = cy + TIT_H + H + 6
            tag = fila["tipo"] if fila["tipo"] else ""
            if tag:
                tw = d.textlength(tag, font=f_tag)
                d.rounded_rectangle([cx, ty, cx + tw + 14, ty + 20], radius=10, fill=COL.get(tag, (90, 90, 90)))
                d.text((cx + 7, ty + 3), tag, font=f_tag, fill=(255, 255, 255))
            texto = " / ".join(x for x in fila["lineas"]) if fila["lineas"] else "(sin frase: silencio o ambiente)"
            for j, ln in enumerate(envolver(d, texto, f_tx, CW, 3)):
                d.text((cx, ty + 26 + j * 20), ln, font=f_tx, fill=INK if fila["lineas"] else MU)
        y += ((len(grupo) + COLS - 1) // COLS) * celda_h + 10
    d.text((PAD * 2, alto - 44), f"{titulo_img} · generado desde la Mesa de prompts", font=f_t, fill=MU)
    img.save("MAPA_PLANOS.png", optimize=False)
    img.save("MAPA_PLANOS.jpg", quality=92, subsampling=0)
    print("MAPA_PLANOS.png / .jpg", img.size)


if a.imagen:
    dibujar_imagen()
