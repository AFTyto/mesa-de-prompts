r"""Subtitulos de UNA PALABRA en amarillo, copia del estilo del original de V810 (Resilia R129), en un .mov ProRes 4444 con transparencia para soltar sobre Premiere.
Medido sobre V810_Reference.mp4 (720x1280, 30 fps) y escalado a 1080x1920 (x1,5):
  - una sola palabra a la vez, MAYUSCULAS, sin signos (solo el apostrofe), centrada: relleno amarillo E2FC02 (R226 G252 B2), contorno negro ~9 px, sombra suave debajo.
  - altura de mayuscula 55,5 px (37 px en 720), linea de base en y=979,5 (653 en 720), centro del texto al 49,6 % de la altura.
  - fuente: la que mejor casa con el original por forma y proporcion es Inter Tight Black (REALIZE 5,63 y DON'T 4,25 de ancho/alto frente a 5,5 y 4,2 medidos).
  - animacion pop-in en cada palabra: escala 1,40 -> 0,87 -> 1,03 -> 1,0 en los 4 primeros fotogramas (al ritmo del original) y se queda.
  - la palabra se mantiene hasta que empieza la siguiente; si hay una pausa larga se quita 0,15 s despues de acabar.
Texto = el guion (manda el guion); TIEMPOS = los de la transcripcion de Premiere ya convertidos a tiempo de secuencia (json con words[start,end]).
Uso (raiz del repo): python herramientas/video/subs_palabra_mov.py --guion guion_texto.txt --stt stt_seq.json --dur 95.56 --fps 25 --salida <carpeta>/V810_ES_subs_original.mov
Coste: solo CPU, 0 $."""
import argparse, difflib, json, pathlib, re, subprocess, sys, unicodedata
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ap = argparse.ArgumentParser()
ap.add_argument("--guion", required=True); ap.add_argument("--stt", required=True); ap.add_argument("--salida", required=True)
ap.add_argument("--dur", type=float, required=True); ap.add_argument("--fps", type=int, default=25)
ap.add_argument("--ancho", type=int, default=1080); ap.add_argument("--alto", type=int, default=1920)
ap.add_argument("--color", default="E2FC02"); ap.add_argument("--cap", type=float, default=55.5, help="altura de mayuscula en px (1080x1920)")
ap.add_argument("--base", type=float, default=979.5, help="y de la linea de base"); ap.add_argument("--contorno", type=int, default=9)
ap.add_argument("--fuente", default=None); ap.add_argument("--pop", default="1.40,0.87,1.03,1.0")
ap.add_argument("--minusculas", action="store_true")
a = ap.parse_args()
FUENTES = [a.fuente] if a.fuente else ["C:/Users/aft-a/AppData/Local/Microsoft/Windows/Fonts/InterTight-Black.ttf", "C:/Windows/Fonts/InterTight-Black.ttf", "C:/Windows/Fonts/ariblk.ttf"]
FUENTE = next(f for f in FUENTES if pathlib.Path(f).exists())
def n1(s):
    s = unicodedata.normalize("NFD", s.lower()); s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ]", " ", s).split()
MARCAS = {"selvia", "balance"}
G = []
for l in open(a.guion, encoding="utf-8-sig"):
    m = re.match(r"^[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ. ]*?: (.*)$", l.rstrip("\r\n"))
    if m:
        for t in m.group(1).split():
            k = n1(t)
            if k: G.append({"d": t, "k": k[0]})
T = []
for w in json.load(open(a.stt, encoding="utf-8"))["words"]:
    if w.get("type") == "word":
        for k in n1(w["text"]): T.append({"d": w["text"], "k": k, "s": float(w["start"]), "e": float(w["end"])})
P = []
for tag, a1, a2, b1, b2 in difflib.SequenceMatcher(None, [g["k"] for g in G], [t["k"] for t in T], autojunk=False).get_opcodes():
    if tag == "equal":
        for g, t in zip(G[a1:a2], T[b1:b2]): P.append((g["d"], t["s"], t["e"]))
    elif tag == "replace":
        gs, ts = G[a1:a2], T[b1:b2]; s0, e0 = ts[0]["s"], ts[-1]["e"]; n = len(gs)
        for i, g in enumerate(gs): P.append((g["d"], s0 + (e0 - s0) * i / n, s0 + (e0 - s0) * (i + 1) / n))
    elif tag == "delete":
        print("en el guion y NO suena:", " ".join(g["d"] for g in G[a1:a2]))
    elif tag == "insert":
        print("suena y NO esta en el guion:", " ".join(t["d"] for t in T[b1:b2]))
def limpio(w):
    w = re.sub(r"[^\w']", "", w.replace("’", "'"), flags=re.U).strip("'")
    return w.lower() if a.minusculas else w.upper()
W = [(limpio(d), s, e) for d, s, e in P if limpio(d)]
W.sort(key=lambda x: x[1]); print(len(W), "palabras")
# fuente: tamano para que la mayuscula mida --cap
f0 = ImageFont.truetype(FUENTE, 200); bb = f0.getbbox("H"); tam = int(200 * a.cap / (bb[3] - bb[1]))
POP = [float(x) for x in a.pop.split(",")]
cache = {}
def sprite(txt, sc):
    k = (txt, round(sc, 2))
    if k in cache: return cache[k]
    f = ImageFont.truetype(FUENTE, max(int(tam * sc), 8)); col = tuple(int(a.color[i:i + 2], 16) for i in (0, 2, 4))
    sw = max(int(a.contorno * sc), 2)
    capy = f.getbbox("H")[3] - f.getbbox("H")[1]; base = a.base - (1 - 1) * 0  # centro vertical de la mayuscula se conserva al escalar
    centro = a.base - a.cap / 2
    im = Image.new("RGBA", (a.ancho, a.alto), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ybase = centro + capy / 2
    sh = Image.new("RGBA", (a.ancho, a.alto), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    ds.text((a.ancho / 2, ybase + 5), txt, font=f, fill=(0, 0, 0, 150), anchor="ms", stroke_width=sw, stroke_fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(4))
    d.text((a.ancho / 2, ybase), txt, font=f, fill=col + (255,), anchor="ms", stroke_width=sw, stroke_fill=(0, 0, 0, 255))
    out = Image.alpha_composite(sh, im); arr = np.asarray(out).tobytes(); cache[k] = arr; return arr
n = int(round(a.dur * a.fps)); vacio = bytes(a.ancho * a.alto * 4)
# palabra activa por fotograma
vis = []
for i, (t, s, e) in enumerate(W):
    nxt = W[i + 1][1] if i + 1 < len(W) else 1e9
    vis.append((t, s, min(nxt, e + 0.15) if nxt - e > 0.35 else nxt))
salida = pathlib.Path(a.salida); salida.parent.mkdir(parents=True, exist_ok=True)
p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{a.ancho}x{a.alto}", "-r", str(a.fps), "-i", "-",
                      "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-vendor", "apl0", str(salida)], stdin=subprocess.PIPE)
j = 0
for fr in range(n):
    tt = fr / a.fps
    while j < len(vis) and vis[j][2] <= tt + 1e-6: j += 1
    if j < len(vis) and vis[j][1] <= tt + 1e-6 < vis[j][2]:
        t, s, e = vis[j]; k = int((tt - s) * a.fps + 1e-6); sc = POP[k] if k < len(POP) else 1.0
        p.stdin.write(sprite(t, sc))
    else:
        p.stdin.write(vacio)
p.stdin.close(); p.wait(); print("OK", salida)
