"""Prepara la carpeta del ARTEFACTO DE REVISION (check/cruz plano a plano) de un video de IA Drama a partir de su mapa de planos.
Plantilla: .claude/skills/drama-ad-machine/assets/artefacto-revision/template.html (se deja intacta; aqui se genera la copia del video).
uso (desde la raiz del repo): python construir_artefacto.py V561 <carpeta_imagenes>[,<otra>...] [--rev=1] [--vers=P019:2,P020:2] [--coleccion=planos_color]
  Busca trabajo/videos/<V>/<carpeta>/P<nnn>_nb21.png (o _A.png) y las publica como ours/P<nnn>.jpg; la referencia sale de REFERENCIA/frames/clip<nnnn>.png.
  Salida: trabajo/videos/<V>/artefacto/{index.html, ref/, ours/, manifest.json}. Publicar con Artifact (files = ref/* y ours/*)."""
import json, re, shutil, sys
from pathlib import Path
from PIL import Image
args = [a for a in sys.argv[1:] if not a.startswith("--")]
V, carpetas = args[0], args[1].split(",")
rev = int(next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--rev=")), 1))
coleccion = next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--coleccion=")), "planos")  # otra coleccion = ronda de revision nueva con todo pendiente (las aprobaciones de la anterior no se tocan)
vers = dict(x.split(":") for x in next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--vers=")), "").split(",") if x)  # P019:2,P020:2 = version de imagen por plano (sube cuando se rehace)
R = Path("trabajo/videos") / V
OUT = R / "artefacto"; (OUT / "ref").mkdir(parents=True, exist_ok=True); (OUT / "ours").mkdir(parents=True, exist_ok=True)
mapa = json.load(open(R / f"MAPA_PLANOS_{V}.json", encoding="utf-8"))
def seg(tc):
    h, m, s, f = map(int, tc.split(":")); return h * 3600 + m * 60 + s + f / 24
def pid(n):
    m = re.match(r"(\d+)([a-z]?)", str(n)); return f"P{int(m.group(1)):03d}{m.group(2).upper()}"
def clip(n):
    return int(re.match(r"\d+", str(n)).group(0))
def frame(n):
    m = re.match(r"(\d+)([a-z]?)", str(n)); return f"clip{int(m.group(1)):03d}{m.group(2)}.png" if m.group(2) else f"clip{int(m.group(1)):04d}.png"
def jpg(src, dst, w):
    im = Image.open(src).convert("RGB"); im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS); im.save(dst, quality=84)
man = []
for p in mapa:
    i = pid(p["n"]); e = dict(id=i, padre=i, ini=round(seg(p["inicio"]), 2), dur=round(p["dur_plano_s"], 2), txt=p.get("linea_guion") or "",
                              camara=p.get("camara"), accion=p.get("accion"), dialogo=p.get("linea_guion") or "")
    ref = R / "REFERENCIA" / "frames" / frame(p["n"])
    ours = next((f for c in carpetas for f in [R / c / f"{i}_nb21.png", R / c / f"{i}_A.png"] if f.exists()), None)
    if ours:
        jpg(ref, OUT / "ref" / f"{i}.jpg", 720); jpg(ours, OUT / "ours" / f"{i}.jpg", 720)
        e.update(ours=f"ours/{i}.jpg", v=int(vers.get(i, rev)))
    man.append(e)
json.dump(man, open(OUT / "manifest.json", "w", encoding="utf-8"), ensure_ascii=False)
tpl = Path(".claude/skills/drama-ad-machine/assets/artefacto-revision/template.html").read_text(encoding="utf-8")
tpl = tpl.replace("V458", V).replace("v458", V.lower()).replace("/*PLANOS_JSON*/null", json.dumps(man, ensure_ascii=False)).replace("<!--MOCK-->", "").replace('db.doc("planos/"', f'db.doc("{coleccion}/"').replace('db.collection("planos")', f'db.collection("{coleccion}")')
(OUT / "index.html").write_text(tpl, encoding="utf-8")
print(len(man), "planos,", len(list((OUT / "ours").glob("*.jpg"))), "con imagen ->", OUT)
