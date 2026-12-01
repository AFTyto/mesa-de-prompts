"""MAPA DE PLANOS FINAL de un clon IA Drama: junta el mapa de planos (tomas, tiempos, habla, escenario) con la imagen FINAL aprobada de cada plano (la primera imagen de cada toma de Omni), copia las imagenes a IMAGENES_FINAL/ y genera un mapa visual.
uso (desde la raiz del repo): python mapa_final.py V561 [carpeta_imagenes_final=IMAGENES/color] [--notas notas.json]
  notas.json = {"P128": "texto para la animacion", ...} (avisos por plano que pasan al mapa)
Salida en trabajo/videos/<V>/MAPA_FINAL/: MAPA_FINAL_<V>.json, MAPA_FINAL_<V>.txt (UTF-8 con BOM, CRLF) y MAPA_VISUAL_<n>.png (8x5 planos por pagina)."""
import json, re, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
args = [a for a in sys.argv[1:] if not a.startswith("--")]
V = args[0]; carp = args[1] if len(args) > 1 else "IMAGENES/color"
R = Path("trabajo/videos") / V; OUT = R / "MAPA_FINAL"; FIN = R / "IMAGENES_FINAL"; OUT.mkdir(exist_ok=True); FIN.mkdir(exist_ok=True)
notas = json.load(open(sys.argv[sys.argv.index("--notas") + 1], encoding="utf-8")) if "--notas" in sys.argv else {}
mapa = json.load(open(R / f"MAPA_PLANOS_{V}.json", encoding="utf-8"))
def pid(n):
    m = re.match(r"(\d+)([a-z]?)", str(n)); return f"P{int(m.group(1)):03d}{m.group(2).upper()}"
filas = []
for p in mapa:
    i = pid(p["n"]); src = R / carp / f"{i}_nb21.png"; dst = FIN / f"{V}_{i}.png"
    shutil.copy(src, dst)
    filas.append(dict(plano=i, n=p["n"], inicio=p["inicio"], fin=p["fin"], dur_plano_s=p["dur_plano_s"], toma_omni_s=p["toma_omni_s"], escena=p["escena"], escenario=p["escenario"],
        personajes=p["personajes"], quien_habla=p["quien_habla"], linea=p.get("linea_guion"), camara=p["camara"], accion=p["accion"], mirada_original=p.get("mirada"),
        imagen_final=str(dst).replace("\\", "/"), fotograma_referencia=f"REFERENCIA/frames/{p['fotograma_referencia'].split('/')[-1]}" if p.get("fotograma_referencia") else None,
        avisos=p.get("avisos"), nota_animacion=notas.get(i)))
json.dump(filas, open(OUT / f"MAPA_FINAL_{V}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
tot = sum(f["toma_omni_s"] for f in filas)
L = [f"MAPA DE PLANOS FINAL {V} - {len(filas)} planos = {len(filas)} tomas de Omni, {tot} s generados (~{tot * 0.07:.0f} USD a 720p, una pasada).",
     "Cada plano lleva su imagen FINAL aprobada (con color igualado) en IMAGENES_FINAL/; es la primera imagen de la toma. Timecodes HH:MM:SS:FF a 24 fps.", ""]
for f in filas:
    L += [f"PLANO {f['n']}  {f['inicio']} -> {f['fin']}  plano {f['dur_plano_s']} s | toma Omni {f['toma_omni_s']} s | escena {f['escena']} | {f['escenario']}",
          f"  Personajes: {'; '.join(f['personajes'])} | Habla: {f['quien_habla']}", f"  Camara: {f['camara']}", f"  Accion: {f['accion']}",
          f"  Linea: {f['linea'] or '-'}", f"  Mirada del original: {f['mirada_original']}", f"  Imagen final: {f['imagen_final']}"]
    if f["nota_animacion"]: L.append(f"  PARA LA ANIMACION: {f['nota_animacion']}")
    if f["avisos"]: L.append(f"  AVISOS: {f['avisos']}")
    L.append("")
txt = "\r\n".join(L).replace("→", "->")
(OUT / f"MAPA_FINAL_{V}.txt").write_bytes(b"\xef\xbb\xbf" + txt.encode("utf-8"))
# mapa visual 8x5
W, H, M = 180, 320, 6
try: ft = ImageFont.truetype("arial.ttf", 13)
except Exception: ft = ImageFont.load_default()
for pg in range(0, len(filas), 40):
    chunk = filas[pg:pg + 40]; rows = (len(chunk) + 7) // 8
    sh = Image.new("RGB", (8 * (W + M) + M, rows * (H + 34 + M) + M), "white"); d = ImageDraw.Draw(sh)
    for k, f in enumerate(chunk):
        x, y = M + (k % 8) * (W + M), M + (k // 8) * (H + 34 + M)
        im = Image.open(R / carp / f"{f['plano']}_nb21.png").convert("RGB").resize((W, H), Image.LANCZOS); sh.paste(im, (x, y + 34))
        d.text((x, y), f"{f['n']}  {f['inicio']}", fill="black", font=ft); d.text((x, y + 17), f"{f['dur_plano_s']} s | Omni {f['toma_omni_s']} s", fill=(90, 90, 90), font=ft)
    sh.save(OUT / f"MAPA_VISUAL_{pg // 40 + 1}.png")
print(len(filas), "planos;", tot, "s de Omni;", "salida", OUT)
