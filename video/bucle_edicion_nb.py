"""Bucle de edicion de UN fotograma con Nano Banana 2.1 (sin pegar ni componer: se edita el fotograma completo).
Gemini escribe el prompt de edicion, NB 2.1 genera, Gemini critica original vs nuevo y se itera. Generaliza el de V739.
Modos:
  bolsa : sustituye la bolsa rival por la de Selvia; guia magenta con la huella de la bolsa original; mide el tamano (tol. 20 %).
  libre : cualquier otro cambio (ingredientes, capsula, tarjeta); sin guia de tamano.
Uso (raiz del repo; el fotograma va en EDITS/<proyecto>/_omni/frames/<clave>.png):
  python herramientas/video/bucle_edicion_nb.py C21 --proyecto V741 --modo bolsa --extra "..." [--refs a.png b.png] [--rondas 3] [--sin-pegatina-texto]
Salida: EDITS/<proyecto>/_omni/bucle/<clave>_r#.png, _r#_critica.json, <clave>_final.png. Imprime tokens de Gemini (texto); cada imagen NB cuesta aparte.
Clave GEMINI_API_KEY de .env (nunca se imprime)."""
import argparse, base64, io, json, re, pathlib, subprocess, sys
import requests
from PIL import Image, ImageDraw
R = pathlib.Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser(); ap.add_argument("clave"); ap.add_argument("--proyecto", required=True); ap.add_argument("--modo", choices=["bolsa", "libre"], default="libre")
ap.add_argument("--rondas", type=int, default=3); ap.add_argument("--extra", default=""); ap.add_argument("--refs", nargs="*", default=[]); ap.add_argument("--tol", type=float, default=0.2); ap.add_argument("--previo", default="")
a = ap.parse_args()
O = pathlib.Path(f"I:/Project Brand Builders/EDITS/{a.proyecto}/_omni"); D = O / "bucle"; D.mkdir(parents=True, exist_ok=True); orig = O / f"frames/{a.clave}.png"
key = re.search(r'^GEMINI_API_KEY\s*=\s*(.+?)\s*$', open(R / '.env', encoding='utf8').read(), re.M).group(1).strip('"\'')
pouch = R / "trabajo/videos/V565/ENV/paquete_selvia.png"
bloque = re.search(r"THE PRODUCT IS A SELVIA POUCH.*", (R / ".claude/skills/statics-selvia/references/BLOQUE_POUCH.txt").read_text(encoding="utf-8"), re.S).group(0)
LIMPIAR = " The source frame has burnt-in editing captions (a grey rounded badge reading REEMPLAZAR and short white outlined caption words such as OIL, SOFTGEL, ONE, FAST, SELLS, RIGHT): remove all of them completely and restore the clean object or background behind them; the result must contain NO text overlays, only the text that physically belongs to objects."
def jpg(p, w=540):
    im = Image.open(p).convert("RGB"); h = int(im.height * w / im.width); b = io.BytesIO(); im.resize((w, h)).save(b, "JPEG", quality=90)
    return {'inline_data': {'mime_type': 'image/jpeg', 'data': base64.b64encode(b.getvalue()).decode()}}
tok = [0, 0]
def gem(parts, schema=None):
    cfg = {'maxOutputTokens': 12000}
    if schema: cfg.update({'responseMimeType': 'application/json', 'responseSchema': schema})
    r = requests.post('https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash:generateContent?key=' + key, json={'contents': [{'parts': parts}], 'generationConfig': cfg}, timeout=600).json()
    u = r.get('usageMetadata', {}); tok[0] += u.get('promptTokenCount', 0); tok[1] += u.get('candidatesTokenCount', 0)
    t = r['candidates'][0]['content']['parts'][-1]['text']; return json.loads(t) if schema else t
CTX = ("Contexto: fotograma de un anuncio animado 3D estilo Pixar realista, que se copia 1 a 1: solo cambia lo que se pide, con Nano Banana 2.1 EDITANDO el fotograma completo (no se puede pegar ni componer). "
       "Mismo encuadre, escala, enfoque, luz, grano, sombras de contacto, fondo azul degradado y estilo de render; sin pegatina; el resto identico (cara, pose, piel, fondo).")
PS = {"type": "OBJECT", "properties": {"prompt": {"type": "STRING"}, "razon": {"type": "STRING"}}, "required": ["prompt"]}
CS = {"type": "OBJECT", "properties": {"nota": {"type": "NUMBER"}, "cambios_pedidos_ok": {"type": "STRING"}, "luz_color_sombras": {"type": "STRING"}, "cambios_no_pedidos": {"type": "STRING"}, "texto_residual": {"type": "STRING"}, "parece_pegatina": {"type": "BOOLEAN"}, "arreglos": {"type": "STRING"}}, "required": ["nota", "arreglos"]}
BS = {"type": "OBJECT", "properties": {"ymin": {"type": "NUMBER"}, "xmin": {"type": "NUMBER"}, "ymax": {"type": "NUMBER"}, "xmax": {"type": "NUMBER"}}, "required": ["ymin", "xmin", "ymax", "xmax"]}
im0 = Image.open(orig).convert("RGB"); W, H = im0.size; guia = None; box = None
if a.modo == "bolsa":
    bx = gem([{'text': "Caja delimitadora (0-1000) de la bolsa/paquete del producto rival tal como se ve, incluida la parte tapada por los dedos, sin la mano ni el brazo. Ignora los rotulos superpuestos (REEMPLAZAR y palabras blancas)."}, jpg(orig)], BS)
    box = (int(bx["xmin"] * W / 1000), int(bx["ymin"] * H / 1000), int(bx["xmax"] * W / 1000), int(bx["ymax"] * H / 1000))
    g = im0.copy(); ImageDraw.Draw(g).rectangle(box, outline=(255, 0, 255), width=max(6, W // 150)); guia = D / f"{a.clave}_guia.png"; g.save(guia)
    print("caja original (px)", box, flush=True)
extra_refs = [pathlib.Path(r_) for r_ in a.refs]
mejor = None; mejor_n = -1; critica = None; previo = pathlib.Path(a.previo) if a.previo else None
for n in range(1, a.rondas + 1):
    P = [{'text': CTX + " Eres ingeniero de prompts de Nano Banana 2.1. Escribe en INGLES el prompt de edicion definitivo para el cambio pedido: " + a.extra +
          (" La bolsa de Selvia debe caber en el rectangulo magenta (huella de la bolsa original), nunca mas grande; describe su escala respecto a algo del propio fotograma, luz lateral, sombra de contacto, mate, mismo desenfoque que su entorno, mismo grano." if a.modo == "bolsa" else " Describe el aspecto, la escala y la colocacion de lo nuevo con las mismas reglas de luz, enfoque y grano que el resto del fotograma.") +
          " No describas al personaje ni el fondo. NO incluyas texto de la bolsa. Maximo 200 palabras."}, {'text': "ORIGINAL:"}, jpg(orig)]
    if a.modo == "bolsa": P += [{'text': "PACKSHOT:"}, jpg(pouch), {'text': "GUIA:"}, jpg(guia)]
    for r_ in extra_refs: P += [{'text': f"REFERENCIA {r_.name}:"}, jpg(r_)]
    if previo: P += [{'text': "MEJOR RESULTADO ANTERIOR:"}, jpg(previo), {'text': "CRITICA:\n" + json.dumps(critica, ensure_ascii=False)}]
    pr = gem(P, PS)
    refs = [str(orig)] + ([str(pouch), str(guia)] if a.modo == "bolsa" else []) + [str(r_) for r_ in extra_refs]
    head = "Edit image 1 (the original frame)."
    if a.modo == "bolsa": head += " Replace the Resilia pouch with the Selvia pouch shown in image 2. Image 3 is the same frame with a MAGENTA RECTANGLE marking the exact footprint of the original pouch: the Selvia pouch must fit entirely inside it, same width and height or smaller, same grip and angle; do NOT draw the magenta rectangle in the result."
    prompt = head + " " + pr["prompt"] + " " + a.extra + (" " + bloque if a.modo == "bolsa" else "") + LIMPIAR + " Any capsule is a glossy BLACK softgel, never amber or gold. Keep absolutely everything else identical to image 1."
    out = D / f"{a.clave}_r{n}.png"; jf = D / f"jobs_{a.clave}_r{n}.json"
    jf.write_text(json.dumps({"jobs": [{"key": f"bucle_{a.clave}_r{n}", "kind": "image", "out": str(out), "prompt": prompt, "refs": refs, "aspect_ratio": "9:16", "image_size": "2K"}]}), encoding="utf-8")
    subprocess.run([sys.executable, str(R / ".claude/skills/drama-ad-machine/scripts/gemini_run.py"), "--jobs", str(jf)], check=True, capture_output=True)
    crit = gem([{'text': CTX + " Eres supervisor de VFX implacable. Compara ORIGINAL y NUEVO. Cambio pedido: " + a.extra + " Puntua de 1 a 10 (10 = indistinguible de un render original, solo cambia lo pedido, sin rotulos superpuestos como REEMPLAZAR ni palabras blancas, sin texto mal escrito en el objeto nuevo). Se concreto en los arreglos."}, {'text': "ORIGINAL:"}, jpg(orig), {'text': "NUEVO:"}, jpg(out)], CS)
    critica = crit
    if a.modo == "bolsa":
        nb = gem([{'text': "Caja delimitadora (0-1000) del paquete marron de Selvia, sin la mano."}, jpg(out)], BS)
        a0 = (box[2] - box[0]) * (box[3] - box[1]); a1 = (nb["xmax"] - nb["xmin"]) * W / 1000 * (nb["ymax"] - nb["ymin"]) * H / 1000
        crit["tamano_ratio"] = round(a1 / a0, 2); crit["tamano_ok"] = abs(a1 / a0 - 1) <= a.tol; print(f"  tamano nuevo/original = {a1/a0:.2f}", "OK" if crit["tamano_ok"] else "FUERA", flush=True)
    (D / f"{a.clave}_r{n}_critica.json").write_text(json.dumps({"prompt": prompt, "razon": pr.get("razon"), "critica": crit}, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = crit.get("tamano_ok", True); score = crit["nota"] + (0 if ok else -3)
    print(f"  ronda {n}: nota {crit['nota']} pegatina={crit.get('parece_pegatina')}", flush=True)
    if score > mejor_n: mejor_n, mejor = score, out
    if ok and crit["nota"] >= 8: break
    previo = mejor
(D / f"{a.clave}_final.png").write_bytes(mejor.read_bytes())
print("FINAL", mejor.name, "nota", mejor_n, "| tokens Gemini entrada/salida", tok[0], tok[1])
