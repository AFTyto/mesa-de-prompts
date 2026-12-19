"""Pasada de ACTING con Gemini (ve el video con audio): una pasada general sobre el original entero y una pasada por escena (plano).
Uso (desde la raiz del repo creative):
  python herramientas/omni/acting_por_escena.py --ref <original.mp4> --shots <shots.json> --guion <Guion - Vxxx.docx> --out <carpeta> --frases "P00=1-2,P01=3-7,..." [--modelo gemini-3.5-flash] [--solo general|escenas] [--planos P00,P03]
Salida: <out>/general.md y <out>/P##.md. Clave GEMINI_API_KEY de .env (no se imprime). Coste: unos miles de tokens por clip (centavos).
shots.json = lista "shots" con from/to en segundos (como el del inpainting)."""
import argparse, base64, json, os, re, subprocess, sys, zipfile, pathlib, requests
ap = argparse.ArgumentParser()
ap.add_argument("--ref", required=True); ap.add_argument("--shots", required=True); ap.add_argument("--guion", required=True)
ap.add_argument("--out", required=True); ap.add_argument("--frases", required=True)
ap.add_argument("--modelo", default="gemini-3.5-flash"); ap.add_argument("--solo", default=""); ap.add_argument("--planos", default="")
a = ap.parse_args()
env = open(".env", encoding="utf8").read()
key = re.search(r"^GEMINI_API_KEY\s*=\s*(.+?)\s*$", env, re.M).group(1).strip("\"'")
out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
x = zipfile.ZipFile(a.guion).read("word/document.xml").decode()
ps = [''.join(re.findall(r'<w:t[^>]*>(.*?)</w:t>', p)) for p in re.findall(r'<w:p[ >].*?</w:p>', x, flags=re.S)]
ps = [p.replace("&amp;", "&").replace("&gt;", ">") for p in ps if p.strip()]
FR = ps[ps.index("GUION") + 1: ps.index("GUION PARA ELEVENLABS")]
shots = {f"T{s['i']:02d}": s for s in json.load(open(a.shots, encoding="utf8"))["shots"]}
rangos = {}
for it in a.frases.split(","):
    k, v = it.split("="); lo, hi = (v.split("-") + [v])[:2]; rangos[k] = (int(lo), int(hi))
def llamar(video, texto):
    b = base64.b64encode(pathlib.Path(video).read_bytes()).decode()
    body = {"contents": [{"parts": [{"inline_data": {"mime_type": "video/mp4", "data": b}}, {"text": texto}]}]}
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{a.modelo}:generateContent?key=" + key, json=body, timeout=600)
    j = r.json()
    try: t = j["candidates"][0]["content"]["parts"][-1]["text"]
    except Exception: t = "BLOQUEADO O ERROR: " + json.dumps(j)[:800]
    u = j.get("usageMetadata", {}); return t, u.get("promptTokenCount"), u.get("candidatesTokenCount")
def corte(ini, fin, dst, ancho):
    cmd = ["ffmpeg", "-y", "-v", "error"] + (["-ss", str(ini), "-t", str(fin - ini)] if ini is not None else []) + ["-i", a.ref, "-vf", f"scale={ancho}:-2", "-c:v", "libx264", "-crf", "27", "-c:a", "aac", "-b:a", "96k", str(dst)]
    subprocess.run(cmd, check=True)
Q_GEN = ("Eres un director de actores. Mira este anuncio completo (un presentador mayor habla a camara en una sala de herboristeria, con objetos sobre la mesa) y describe su ACTING GLOBAL para que otro equipo lo copie 1:1 con otro actor: "
 "1) energia y ritmo general y como cambian a lo largo del anuncio (inicio, desarrollo, cierre); 2) vocabulario de gestos que repite (manos, dedo, cabeza, cejas, inclinacion hacia camara, risas, silbidos, resoplidos); 3) como maneja los objetos (los coge antes o durante la frase, los muestra al lente, los suelta); "
 "4) como usa las pausas y los silencios (cuando calla y que hace entonces); 5) mirada: a camara, al objeto, a otro lado, y cuando cambia; 6) voz: tono, volumen, donde acentua, si baja la voz para confidencias; 7) emociones por tramos (curioso, indignado, tierno, urgente...); 8) tics o rasgos de personalidad que lo hacen creible. "
 "No inventes: si algo no se ve o no se oye, dilo. Responde en espanol, en lista corta y concreta.")
def q_escena(cod, frases):
    f = "\n".join(f"  {n}. {FR[n-1]}" for n in frases)
    return (f"Eres un director de actores. Este fragmento es la escena {cod} de un anuncio (presentador mayor, a camara, con objetos en la mesa). El audio original esta en ingles; lo que dira nuestro actor, en espanol, son estas frases (reemplazan a lo hablado, en el mismo orden):\n{f}\n\n"
     "Describe el ACTING de forma que se pueda copiar 1:1. Entrega: A) una LISTA ORDENADA de acciones fisicas (sin segundos exactos), cada una marcada RAPIDA o LENTA, y a que frase en espanol corresponde (por su numero) segun lo que dice en ingles en ese momento; "
     "B) objetos: cuales coge, muestra, suelta o toca, con que mano, cuando (antes o durante la frase) y que ocurre con ellos (liquidos que vierte, cosas que parte o abre); C) mirada: a camara, al objeto, al lado; cuando cambia; "
     "D) cabeza, cejas, boca, hombros, postura, cuanto se acerca o se aleja de camara; E) emocion y voz: tono, volumen, ritmo, donde acentua, risas, resoplidos, silbidos o cualquier sonido que no sea palabra; F) pausas: cuando calla, cuanto aproximadamente y que hace durante la pausa; "
     "G) lo que pasa en los primeros y ultimos 0,5 s; H) si la camara esta fija o se mueve. Aparte, marca con claridad cualquier accion que sea dificil o delicada para generar con IA (cortar o romper cosas, liquidos, objetos que cambian). No inventes: si algo no se ve, dilo. Responde en espanol.")
if a.solo in ("", "general"):
    tmp = out / "_ref_480.mp4"; corte(None, None, tmp, 480)
    t, pi, po = llamar(tmp, Q_GEN); (out / "general.md").write_text("# Acting general (original completo)\n\n" + t + "\n", encoding="utf8")
    print("general listo, tokens", pi, po, flush=True); tmp.unlink()
if a.solo in ("", "escenas"):
    sel = a.planos.split(",") if a.planos else list(rangos)
    for cod in sel:
        s = shots[cod]; lo, hi = rangos[cod]; tmp = out / f"_seg_{cod}.mp4"; corte(s["from"], s["to"], tmp, 540)
        t, pi, po = llamar(tmp, q_escena(cod, range(lo, hi + 1)))
        (out / f"{cod}.md").write_text(f"# {cod} (original {s['from']:.2f}-{s['to']:.2f} s) | frases {lo}-{hi}\n\n" + t + "\n", encoding="utf8")
        print(cod, "listo, tokens", pi, po, flush=True); tmp.unlink()
