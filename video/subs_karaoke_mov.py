r"""Subtitulos «karaoke» (la palabra que suena en amarillo, el resto en blanco) en un .mov con TRANSPARENCIA (ProRes 4444 con alfa), para soltar sobre la secuencia en Premiere.
Estilo copiado del original de V565 (Tavio): 1-4 palabras por cue, una linea centrada en el tercio inferior, letra gruesa (Montserrat ExtraBold), contorno negro,
la palabra activa en amarillo que va saltando de palabra en palabra. Texto en minusculas (regla de Anton: nunca todo en mayusculas; mayuscula tras punto y en nombres propios).

Fuente del TEXTO: el guion (guion_texto.txt, lineas «PERSONAJE: frase»); fuente de los TIEMPOS: la transcripcion de la mezcla final con ElevenLabs (JSON con words[start,end]).
Se alinean palabra a palabra; lo que el guion tiene y NO suena en la mezcla no se subtitula (los subtitulos siguen al audio); si suena otra palabra distinta (p. ej. «barriga» por «panza»)
se subtitula la que suena. Cifras de dos o mas digitos en numeros (15, 12, 20, 28). Los cortes de cue respetan la guia de segmentacion (conocimiento/formacion/SEGMENTACION-SUBTITULOS.md):
corte tras punto, coma o pausa larga; un cue no acaba en articulo, preposicion, conjuncion ni pronombre atono (esos se pasan al cue siguiente).

Uso (desde la raiz del repo):
  python herramientas/video/subs_karaoke_mov.py --guion trabajo/videos/V565/guion_texto.txt --stt <transcripcion_elevenlabs.json> --salida <carpeta>/V565_subs.mov [--dur 299.3] [--cy 1480] [--prueba 20-40]
  --prueba A-B  renderiza solo ese tramo en segundos (para revisar el estilo rapido).
Deja ademas <salida>.ass y <salida>_cues.txt (lista de cues con tiempos, para revisar).
Coste: solo CPU, 0 $. El peso lo controla el propio ProRes 4444 (fotogramas casi vacios pesan muy poco)."""
import argparse
import difflib
import json
import math
import pathlib
import re
import subprocess
import sys
import unicodedata

ap = argparse.ArgumentParser()
ap.add_argument("--guion", required=True)
ap.add_argument("--stt", required=True)
ap.add_argument("--salida", required=True)
ap.add_argument("--dur", type=float, default=None)
ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--ancho", type=int, default=1080)
ap.add_argument("--alto", type=int, default=1920)
ap.add_argument("--cy", type=int, default=1480, help="y del centro del texto (el original esta al 77 % de la altura)")
ap.add_argument("--tam", type=int, default=84)
ap.add_argument("--maxpal", type=int, default=4)
ap.add_argument("--fuente", default=None, help="carpeta con Montserrat-ExtraBold.ttf (por defecto C:/Windows/Fonts)")
ap.add_argument("--color", default="F0FF00", help="amarillo de la palabra activa (RRGGBB)")
ap.add_argument("--prueba", default=None)
a = ap.parse_args()

NUM = {"quince": "15", "doce": "12", "veinte": "20", "veintiocho": "28"}
DEBILES = set("a ante bajo con contra de del desde en entre hacia hasta para por segun sin sobre tras y e o u ni que pero porque como si el la los las lo un una unos unas "
              "al mi tu su me te se le les nos es no mas muy ya tan tanto tanta bien mal".split())


def norm1(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ:]", " ", s).split()


def clave(w):
    return [NUM.get(x, x) for x in norm1(w)]


# ---- guion -> palabras (con puntuacion), marcando fin de linea de dialogo
G = []   # dict(disp, k, fin_linea)
for linea in open(a.guion, encoding="utf-8-sig"):
    m = re.match(r"^(ROXANA|GERARDO|CLAUDIA|COACH RICARDO)(?: \(voz en off\))?: (.*)$", linea.rstrip("\r\n"))
    if not m:
        continue
    toks = m.group(2).split()
    for i, t in enumerate(toks):
        ks = clave(t)
        if not ks:
            continue
        G.append({"disp": t, "k": ks[0], "fin": i == len(toks) - 1})

# ---- stt -> palabras con tiempos
j = json.load(open(a.stt, encoding="utf-8"))
T = []
for w in j["words"]:
    if w.get("type") != "word":
        continue
    for k in clave(w["text"]):
        T.append({"disp": w["text"], "k": k, "s": float(w["start"]), "e": float(w["end"])})

sm = difflib.SequenceMatcher(None, [g["k"] for g in G], [t["k"] for t in T], autojunk=False)
P = []   # palabras finales: disp, s, e, fin
informe = []
for tag, a1, a2, b1, b2 in sm.get_opcodes():
    if tag == "equal":
        for g, t in zip(G[a1:a2], T[b1:b2]):
            P.append({"disp": g["disp"], "s": t["s"], "e": t["e"], "fin": g["fin"]})
    elif tag == "replace":
        gs, ts = G[a1:a2], T[b1:b2]
        s0, e0 = ts[0]["s"], ts[-1]["e"]
        if len(gs) == 1 and len(ts) == 1 and not re.search(r"\d", ts[0]["disp"]):
            # suena otra palabra distinta: se subtitula la que suena, con la puntuacion del guion
            pre = re.match(r"^[¿¡\"'(]*", gs[0]["disp"]).group(0)
            suf = re.search(r"[\.,;:!?\"')]*$", gs[0]["disp"]).group(0)
            nueva = re.sub(r"[¿¡?!\.,;:\"'()]", "", ts[0]["disp"])
            informe.append(f"suena «{nueva}» y el guion dice «{gs[0]['disp']}»: se subtitula «{nueva}»")
            P.append({"disp": pre + nueva + suf, "s": s0, "e": e0, "fin": gs[0]["fin"]})
        else:
            n = len(gs)
            for i, g in enumerate(gs):
                P.append({"disp": g["disp"], "s": s0 + (e0 - s0) * i / n, "e": s0 + (e0 - s0) * (i + 1) / n, "fin": g["fin"]})
    elif tag == "delete":
        informe.append("en el guion y NO suena (sin subtitulo): " + " ".join(g["disp"] for g in G[a1:a2]))
    # insert: palabras que suenan y no estan en el guion -> se ignoran (se avisa)
    elif tag == "insert":
        informe.append("suena y NO esta en el guion (sin subtitulo): " + " ".join(t["disp"] for t in T[b1:b2]))

# cifras a numeros y minusculas por defecto ya vienen del guion (frase con mayuscula inicial); las cifras de 2+ digitos en numero
for p in P:
    p["disp"] = re.sub(r"\b(quince|doce|veinte|veintiocho)\b", lambda m: NUM[m.group(1).lower()], p["disp"], flags=re.I)


def limpia_pal(p):
    return re.sub(r"[¿¡?!\.,;:\"'()]", "", p["disp"]).lower()


# ---- cues
cues = []
cur = []


def cierra():
    global cur
    if cur:
        cues.append(cur)
    cur = []


for i, p in enumerate(P):
    cur.append(p)
    sig = P[i + 1] if i + 1 < len(P) else None
    fin_frase = bool(re.search(r"[\.\?!]$", p["disp"])) or p["fin"] or sig is None
    coma = bool(re.search(r"[,;:]$", p["disp"])) and len(cur) >= 2
    hueco = sig["s"] - p["e"] if sig is not None else 0
    pausa = sig is not None and hueco > 0.55 and (limpia_pal(p) not in DEBILES or hueco > 1.2)
    lleno = len(cur) >= a.maxpal
    if fin_frase or coma or pausa or lleno:
        # un cue no acaba en palabra debil: se pasa al siguiente cue (salvo que sea fin de frase o pausa larga)
        carry = []
        if not (fin_frase or pausa):
            while len(cur) > 1 and limpia_pal(cur[-1]) in DEBILES:
                carry.insert(0, cur.pop())
        cierra()
        cur = carry
# fusion de cues de 1 palabra debil sueltos con el siguiente si no hay pausa
fus = []
for c in cues:
    if fus and len(fus[-1]) == 1 and limpia_pal(fus[-1][0]) in DEBILES and len(fus[-1] + c) <= a.maxpal and c[0]["s"] - fus[-1][0]["e"] < 0.4:
        fus[-1] = fus[-1] + c
    else:
        fus.append(c)
cues = fus

# ---- ass
FPS = a.fps


def frame_arriba(t):
    return math.ceil(t * FPS - 1e-6) / FPS


def cs(t):
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


amarillo = a.color
bgr = f"&H{amarillo[4:6]}{amarillo[2:4]}{amarillo[0:2]}&"
ev = []
txt_cues = []
for ci, c in enumerate(cues):
    palabras = [p["disp"] for p in c]
    # minusculas salvo el principio de frase (mayuscula tras punto / inicio de linea) y nombres propios: se parte de la forma del guion tal cual
    ini = frame_arriba(c[0]["s"])
    sig_ini = frame_arriba(cues[ci + 1][0]["s"]) if ci + 1 < len(cues) else None
    fin_cue = frame_arriba(c[-1]["e"]) + 0.12
    if sig_ini is not None:
        fin_cue = sig_ini if sig_ini - fin_cue < 0.35 else fin_cue
    # dos lineas si es muy largo
    total = sum(len(x) for x in palabras) + len(palabras) - 1
    corte = None
    if total > 24 and len(palabras) >= 2:
        mejor = min(range(1, len(palabras)), key=lambda k: abs(sum(len(x) + 1 for x in palabras[:k]) - sum(len(x) + 1 for x in palabras[k:])))
        corte = mejor
    for i, p in enumerate(c):
        ini_i = frame_arriba(p["s"]) if i > 0 else ini
        fin_i = frame_arriba(c[i + 1]["s"]) if i + 1 < len(c) else fin_cue
        if fin_i <= ini_i:
            fin_i = ini_i + 1 / FPS
        partes = []
        for k, w in enumerate(palabras):
            if corte is not None and k == corte:
                partes.append("\\N")
            elif k > 0:
                partes.append(" ")
            partes.append(("{\\c" + bgr + "}" + w + "{\\c&HFFFFFF&}") if k == i else w)
        ev.append((ini_i, fin_i, "".join(partes)))
    txt_cues.append(f"{cs(ini)} -> {cs(fin_cue)}  " + " ".join(palabras))

dur = a.dur or (frame_arriba(P[-1]["e"]) + 0.3)
t_ini, t_fin = 0.0, dur
if a.prueba:
    t_ini, t_fin = [float(x) for x in a.prueba.split("-")]
    ev = [(max(s, t_ini) - t_ini, min(e, t_fin) - t_ini, tx) for s, e, tx in ev if e > t_ini and s < t_fin]
    dur = t_fin - t_ini

salida = pathlib.Path(a.salida)
salida.parent.mkdir(parents=True, exist_ok=True)
ass = salida.with_suffix(".ass")
cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {a.ancho}
PlayResY: {a.alto}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Karaoke,Montserrat ExtraBold,{a.tam},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,6,3,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
lineas = [f"Dialogue: 0,{cs(s)},{cs(e)},Karaoke,,0,0,0,,{{\\pos({a.ancho // 2},{a.cy})}}{tx}" for s, e, tx in ev]
ass.write_text(cab + "\n".join(lineas) + "\n", encoding="utf-8")
# Matte de alfa: el filtro subtitles no deja alfa sobre fondo transparente, asi que se renderiza (1) el color sobre negro y (2) un matte en blanco (texto + contorno + sombra al 50 %)
# y se unen con alphamerge. El borde antialias del color ya viene mezclado con negro (= el contorno), asi que no sale halo.
matte = salida.with_name(salida.stem + "_matte.ass")
cab_m = cab.replace("&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000", "&H00FFFFFF,&H00FFFFFF,&H00FFFFFF,&H00808080")
lineas_m = [re.sub(r"\{\\c&H[0-9A-Fa-f]{6}&\}", "", l) for l in lineas]
matte.write_text(cab_m + "\n".join(lineas_m) + "\n", encoding="utf-8")
pathlib.Path(str(salida.with_suffix("")) + "_cues.txt").write_text("\n".join(txt_cues + ["", "AVISOS DE ALINEACION:"] + informe) + "\n", encoding="utf-8")

import shutil
origen_fuente = pathlib.Path(a.fuente or "C:/Windows/Fonts") / "Montserrat-ExtraBold.ttf"
fdir = ass.parent / "_fuentes_subs"
fdir.mkdir(exist_ok=True)
shutil.copy2(origen_fuente, fdir / origen_fuente.name)   # libass: la fuente al lado del .ass (evita los dos puntos de C: en el filtro)
fuentes = "_fuentes_subs"
dir_ass = str(ass.parent)
fc = (f"[0:v]subtitles='{ass.name}':fontsdir='{fuentes}',format=rgb24[c];[1:v]subtitles='{matte.name}':fontsdir='{fuentes}',format=gray[m];"
      f"[c][m]alphamerge,format=yuva444p10le[v]")
base = f"color=c=black:s={a.ancho}x{a.alto}:r={FPS}:d={dur:.3f}"
cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", base, "-f", "lavfi", "-i", base, "-filter_complex", fc, "-map", "[v]",
       "-c:v", "prores_ks", "-profile:v", "4", "-vendor", "apl0", "-pix_fmt", "yuva444p10le", "-an", str(salida)]
r = subprocess.run(cmd, capture_output=True, text=True, cwd=dir_ass)
if r.returncode != 0:
    print("ERROR ffmpeg:", r.stderr[-600:])
    sys.exit(1)
print(f"{len(cues)} cues, {len(ev)} eventos; {salida} ({salida.stat().st_size / 1e6:.0f} MB, {dur:.1f} s)")
for x in informe:
    print("AVISO:", x)
