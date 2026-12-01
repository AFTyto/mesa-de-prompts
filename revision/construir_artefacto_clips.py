"""Prepara la carpeta del ARTEFACTO DE CLIPS (referencia y nuestro clip lado a lado y sincronizados, con check/cruz) de un clon IA Drama.
Plantilla: .claude/skills/drama-ad-machine/assets/artefacto-revision/template_clips.html (se deja intacta).
uso (desde la raiz del repo): python construir_artefacto_clips.py V561 P001-P012 [--coleccion=clips] [--sin=P082,P084] [--vers=P011:2]
  planos = lista separada por comas y/o rangos (P001-P012,P020). Usa REFERENCIA/<V>_Reference.mp4 (recorta cada plano), TOMAS/<plano>.mp4 (nuestro clip) y MAPA_FINAL/MAPA_FINAL_<V>.json.
  Salida: trabajo/videos/<V>/artefacto_clips/{index.html, ref/, ours/, manifest.json}. Los dos mp4 de cada plano se recodifican pequenos (360 px de ancho)."""
import json, re, subprocess, sys
from pathlib import Path

args = [a for a in sys.argv[1:] if not a.startswith("--")]
V = args[0]
sel = args[1]
coleccion = next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--coleccion=")), "clips")
vers = dict(x.split(":") for x in next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--vers=")), "").split(",") if x)  # P011:2 = version del clip (sube al rehacer la toma)
sin = set(next((a.split("=")[1] for a in sys.argv[1:] if a.startswith("--sin=")), "").split(","))
R = Path("trabajo/videos") / V
OUT = R / "artefacto_clips"
(OUT / "ref").mkdir(parents=True, exist_ok=True)
(OUT / "ours").mkdir(exist_ok=True)
REF = R / "REFERENCIA" / f"{V}_Reference.mp4"
mapa = {p["plano"]: p for p in json.load(open(R / "MAPA_FINAL" / f"MAPA_FINAL_{V}.json", encoding="utf-8"))}
orden = list(mapa)


def seg(tc):
    h, m, s, f = map(int, tc.split(":"))
    return h * 3600 + m * 60 + s + f / 24


def expande(s):
    out = []
    for t in s.split(","):
        t = t.strip()
        if "-" in t:
            a, b = t.split("-")
            ia, ib = orden.index(a), orden.index(b)
            out += orden[ia:ib + 1]
        elif t:
            out.append(t)
    return out


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).decode())


planos = []
for i in expande(sel):
    if i in sin:
        continue
    clip = R / "TOMAS" / f"{i}.mp4"
    if not clip.exists():
        print("sin toma:", i)
        continue
    p = mapa[i]
    ini, tramo, cd = seg(p["inicio"]), float(p["dur_plano_s"]), dur(clip)
    habla = bool(p.get("linea")) and "en off" not in str(p.get("quien_habla", "")).lower() and "(voz en off)" not in str(p.get("linea") or "").lower()
    fin = cd  # SIEMPRE la toma entera (habladas y mudas): Anton elige la parte que mas le gusta
    # Sin recomprimir (regla de Anton): nuestra toma se copia tal cual (stream copy) y la referencia se corta a su resolucion nativa con calidad alta,
    # para ver todo a maxima calidad en pantalla completa. Un artefacto admite 15 MB por fichero: si una toma lo supera, avisa.
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-c", "copy", "-movflags", "+faststart", str(OUT / "ours" / f"{i}.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ini:.3f}", "-t", f"{tramo:.3f}", "-i", str(REF), "-c:v", "libx264", "-crf", "14", "-preset", "medium",
                    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(OUT / "ref" / f"{i}.mp4")], check=True)
    for q in (OUT / "ours" / f"{i}.mp4", OUT / "ref" / f"{i}.mp4"):
        if q.stat().st_size > 15 * 1024 * 1024:
            print("AVISO >15 MB (no cabe en un artefacto):", q, round(q.stat().st_size / 2**20, 1), "MB")
    qc = [f"toma de {cd:.1f} s, plano de {tramo:.1f} s"]
    if habla:
        qc.append("habla en pantalla")
    planos.append({"id": i, "padre": i, "ini": round(ini, 2), "dur": round(tramo, 2), "txt": p.get("linea") or "", "listo": True, "v": int(vers.get(i, 1)), "final": round(fin, 2), "tramo": round(tramo, 2),
                   "gen": round(cd, 1), "qc": " | ".join(qc), "camara": p.get("camara") or "", "accion": p.get("accion") or "", "dialogo": p.get("linea") or ""})
json.dump(planos, open(OUT / "manifest.json", "w", encoding="utf-8"), ensure_ascii=False)
tpl = Path(".claude/skills/drama-ad-machine/assets/artefacto-revision/template_clips.html").read_text(encoding="utf-8")
tpl = (tpl.replace("V458", V).replace("v458", V.lower()).replace("/*PLANOS_JSON*/null", json.dumps(planos, ensure_ascii=False))
       .replace('db.doc("clips/"', f'db.doc("{coleccion}/"').replace('db.collection("clips")', f'db.collection("{coleccion}")'))
(OUT / "index.html").write_text(tpl, encoding="utf-8")
tot = sum(f.stat().st_size for f in OUT.rglob("*.mp4"))
print(len(planos), "clips,", round(tot / 1e6, 1), "MB ->", OUT)
