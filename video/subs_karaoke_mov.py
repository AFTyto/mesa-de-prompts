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
ap.add_argument("--fontname", default="Montserrat ExtraBold", help="nombre interno de la fuente (libass)")
ap.add_argument("--fontfile", default="Montserrat-ExtraBold.ttf", help="fichero .ttf dentro de --fuente")
ap.add_argument("--bold", type=int, default=0)
ap.add_argument("--italic", type=int, default=0)
ap.add_argument("--contorno", type=float, default=6)
ap.add_argument("--sombra", type=float, default=3)
ap.add_argument("--espaciado", type=float, default=0, help="separacion extra entre letras (px)")
ap.add_argument("--color", default="F0FF00", help="amarillo de la palabra activa (RRGGBB)")
ap.add_argument("--prueba", default=None)
ap.add_argument("--grupos", default=None, help="txt con un cue por linea (cortes por sentido hechos a mano); las palabras deben coincidir una a una con las del guion")
ap.add_argument("--cortes", default=None, help="cortes de la secuencia de Premiere (json con lista de segundos, o txt con un segundo por linea): cada cambio de cue que caiga a --tol fotogramas de un corte se clava en el corte")
ap.add_argument("--tol", type=int, default=3, help="fotogramas que se permite ADELANTAR un cue (aparece antes que la voz) para clavarlo en un corte (por defecto 3)")
ap.add_argument("--tol-tarde", type=int, default=6, help="fotogramas que se permite RETRASAR un cue (aparece despues de que empiece la voz) para clavarlo en un corte (por defecto 6)")
ap.add_argument("--manda-guion", action="store_true", help="si suena una palabra distinta a la del guion (1 a 1), se subtitula la del guion (el transcriptor oyo mal)")
ap.add_argument("--mayus", action="store_true", help="todo en MAYUSCULAS (cuando el original va asi)")
a = ap.parse_args()

NUM = {"quince": "15", "doce": "12", "veinte": "20", "veintiocho": "28", "diez": "10", "sesenta": "60", "setenta": "70"}
MARCAS = {"selvia", "balance"}   # nombres de marca: si el transcriptor los oye mal, manda el guion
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
    m = re.match(r"^[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ. ]*?(?: \([^)]*\))?: (.*)$", linea.rstrip("\r\n"))
    if not m:
        continue
    toks = m.group(1).split()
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
    ks = clave(w["text"].replace("%", " por ciento"))   # "70%" suena "setenta por ciento": tres palabras que se reparten el tiempo
    s0, e0 = float(w["start"]), float(w["end"])
    for n, k in enumerate(ks):
        T.append({"disp": w["text"], "k": k, "s": s0 + (e0 - s0) * n / len(ks), "e": s0 + (e0 - s0) * (n + 1) / len(ks)})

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
        if len(gs) == 1 and len(ts) == 1 and gs[0]["k"] in MARCAS:
            # el transcriptor oyo mal el nombre de la marca (Serbia por Selvia): manda el guion
            informe.append(f"marca: suena «{ts[0]['disp']}» y el guion dice «{gs[0]['disp']}»: se subtitula la del guion")
            P.append({"disp": gs[0]["disp"], "s": s0, "e": e0, "fin": gs[0]["fin"]})
        elif a.manda_guion and len(gs) == len(ts):
            informe.append("manda el guion: " + " ".join(f"«{t['disp']}»->«{g['disp']}»" for g, t in zip(gs, ts)))
            for g, t in zip(gs, ts):
                P.append({"disp": g["disp"], "s": t["s"], "e": t["e"], "fin": g["fin"]})
        elif len(gs) == 1 and len(ts) == 1 and not re.search(r"\d", ts[0]["disp"]):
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
    p["disp"] = re.sub(r"\b(quince|doce|veinte|veintiocho|diez|sesenta|setenta)\b", lambda m: NUM[m.group(1).lower()], p["disp"], flags=re.I)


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
if a.grupos:
    # cortes a mano: cada linea del txt es un cue; se reparten las palabras de P en orden
    cues = []
    k = 0
    for ln in open(a.grupos, encoding="utf-8-sig"):
        n = len(ln.split())
        if n:
            cues.append(P[k:k + n])
            ref = [re.sub(r"[¿¡?!\.,;:]", "", x).lower() for x in ln.split()]
            got = [re.sub(r"[¿¡?!\.,;:]", "", x["disp"]).lower() for x in P[k:k + n]]
            if ref != got:
                sys.exit(f"--grupos no coincide con el guion en el cue {len(cues)}: {ref} vs {got}")
            k += n
    if k != len(P):
        sys.exit(f"--grupos cubre {k} palabras y el guion alineado tiene {len(P)}")
# fusion de cues de 1 palabra debil sueltos con el siguiente si no hay pausa
fus = []
for c in cues:
    if fus and len(fus[-1]) == 1 and limpia_pal(fus[-1][0]) in DEBILES and len(fus[-1] + c) <= a.maxpal and c[0]["s"] - fus[-1][0]["e"] < 0.4:
        fus[-1] = fus[-1] + c
    else:
        fus.append(c)
if not a.grupos:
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
HOLD = round(0.12 * FPS)


def FR(t):
    return int(round(frame_arriba(t) * FPS))


# ---- tiempos de cada cue en fotogramas (entra con la voz; sale al acabar la ultima palabra + retencion, o cuando entra el siguiente)
ini_f = [FR(c[0]["s"]) for c in cues]
fin_f = []
for ci, c in enumerate(cues):
    f = FR(c[-1]["e"]) + HOLD
    if ci + 1 < len(cues) and ini_f[ci + 1] - f < 0.35 * FPS:
        f = ini_f[ci + 1]
    fin_f.append(f)


def sf(c, k):
    """fotograma en que empieza la palabra k del cue c (la 0 es el inicio del cue)"""
    return FR(c[k]["s"])


# ---- ajuste a los cortes de la secuencia: un cambio de cue a <= tol fotogramas de un corte se clava en el corte
rep_cortes = []
if a.cortes:
    raw = pathlib.Path(a.cortes).read_text(encoding="utf-8-sig").strip()
    lst = json.loads(raw) if raw.startswith("[") else [float(x) for x in raw.split()]
    CUTS = sorted({int(round(float(x) * FPS)) for x in lst})

    def vecino(f):
        return min(CUTS, key=lambda x: (abs(x - f), x))

    n = len(cues)
    for ci in range(n):
        c = cues[ci]
        txt = " ".join(p["disp"] for p in c)
        seg_pal = sf(c, 1) if len(c) > 1 else None
        # --- entrada del cue ci (y salida del anterior si es el mismo cambio)
        b = ini_f[ci]
        cut = vecino(b)
        d = cut - b
        cont = ci > 0 and fin_f[ci - 1] == ini_f[ci]
        if d == 0:
            rep_cortes.append(f"EN CORTE  f{b:>5} ({b / FPS:7.2f}s) entra «{txt}»")
        elif (d < 0 and -d <= a.tol) or (d > 0 and d <= a.tol_tarde):
            prev = cues[ci - 1] if ci > 0 else None
            lim_inf = max(ini_f[ci - 1], sf(prev, len(prev) - 1)) if cont else (fin_f[ci - 1] if ci > 0 else -1)
            lim_sup = fin_f[ci] - 2
            if cut > lim_inf and cut <= lim_sup:
                ini_f[ci] = cut
                if cont:
                    fin_f[ci - 1] = cut
                rep_cortes.append(f"AJUSTADO  f{b:>5} -> f{cut:>5} ({d:+d} fot.) entra «{txt}»")
            else:
                rep_cortes.append(f"NO CABE   f{b:>5} corte a {d:+d} fot. pero no se puede mover «{txt}»")
        elif abs(d) <= 10:
            rep_cortes.append(f"REVISAR   f{b:>5} corte a {d:+d} fot. (fuera de tolerancia) entra «{txt}»")
        # --- salida del cue ci cuando no enlaza con el siguiente
        enlaza = ci + 1 < n and fin_f[ci] == ini_f[ci + 1]
        if not enlaza:
            e_f = FR(c[-1]["e"])
            f = fin_f[ci]
            cands = [x for x in CUTS if e_f - a.tol <= x <= f + a.tol]
            if cands:
                cut = min(cands, key=lambda x: (abs(x - f), x))
                ult = sf(c, len(c) - 1) if len(c) > 1 else ini_f[ci]
                if cut > max(ult, ini_f[ci]) and cut != f:
                    rep_cortes.append(f"AJUSTADO  f{f:>5} -> f{cut:>5} ({cut - f:+d} fot.) sale «{txt}»")
                    fin_f[ci] = cut
                elif cut == f:
                    rep_cortes.append(f"EN CORTE  f{f:>5} ({f / FPS:7.2f}s) sale «{txt}»")

for ci, c in enumerate(cues):
    palabras = [p["disp"].upper() if a.mayus else p["disp"] for p in c]
    ini = ini_f[ci] / FPS
    fin_cue = fin_f[ci] / FPS
    # dos lineas si es muy largo
    total = sum(len(x) for x in palabras) + len(palabras) - 1
    corte = None
    if total > 24 and len(palabras) >= 2:
        mejor = min(range(1, len(palabras)), key=lambda k: abs(sum(len(x) + 1 for x in palabras[:k]) - sum(len(x) + 1 for x in palabras[k:])))
        corte = mejor
    prev_f = ini_f[ci]
    for i, p in enumerate(c):
        ini_fr = ini_f[ci] if i == 0 else max(sf(c, i), prev_f + 1)
        fin_fr = fin_f[ci] if i + 1 == len(c) else max(sf(c, i + 1), ini_fr + 1)
        if fin_fr <= ini_fr:
            fin_fr = ini_fr + 1
        prev_f = ini_fr
        partes = []
        for k, w in enumerate(palabras):
            if corte is not None and k == corte:
                partes.append("\\N")
            elif k > 0:
                partes.append(" ")
            partes.append(("{\\c" + bgr + "}" + w + "{\\c&HFFFFFF&}") if k == i else w)
        ev.append((ini_fr / FPS, fin_fr / FPS, "".join(partes)))
    txt_cues.append(f"{cs(ini)} -> {cs(fin_cue)}  " + " ".join(palabras))

dur = a.dur or (frame_arriba(P[-1]["e"]) + 0.3)
t_ini, t_fin = 0.0, dur
if a.prueba:
    t_ini, t_fin = [float(x) for x in a.prueba.split("-")]
    ev = [(max(s, t_ini) - t_ini, min(e, t_fin) - t_ini, tx) for s, e, tx in ev if e > t_ini and s < t_fin]
    dur = t_fin - t_ini

print("AVISO: este script solo da los cues (x_cues.txt) y los cortes. Los subtitulos de entrega van en CAJAS: usa subs_cajas_mov.py (o subs_original_*_mov.py si el original lleva otro estilo; mide el original antes).")
salida = pathlib.Path(a.salida).resolve()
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
Style: Karaoke,{a.fontname},{a.tam},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,{-a.bold},{-a.italic},0,0,100,100,{a.espaciado},0,1,{a.contorno},{a.sombra},5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
# el filtro subtitles de ffmpeg trunca el pts a milisegundos (32.76 s llega como 32759 ms) y un evento que empieza justo en el fotograma entraria un fotograma tarde:
# se adelantan 10 ms todos los tiempos (un centisegundo, que es la resolucion del .ass); no cambia ningun fotograma, solo evita el redondeo
EPS = 0.01
lineas = [f"Dialogue: 0,{cs(max(s - EPS, 0))},{cs(max(e - EPS, 0))},Karaoke,,0,0,0,,{{\\pos({a.ancho // 2},{a.cy})}}{tx}" for s, e, tx in ev]
ass.write_text(cab + "\n".join(lineas) + "\n", encoding="utf-8")
# Matte de alfa: el filtro subtitles no deja alfa sobre fondo transparente, asi que se renderiza (1) el color sobre negro y (2) un matte en blanco (texto + contorno + sombra al 50 %)
# y se unen con alphamerge. El borde antialias del color ya viene mezclado con negro (= el contorno), asi que no sale halo.
matte = salida.with_name(salida.stem + "_matte.ass")
cab_m = cab.replace("&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000", "&H00FFFFFF,&H00FFFFFF,&H00FFFFFF,&H00808080")
lineas_m = [re.sub(r"\{\\c&H[0-9A-Fa-f]{6}&\}", "", l) for l in lineas]
matte.write_text(cab_m + "\n".join(lineas_m) + "\n", encoding="utf-8")
if rep_cortes:
    pathlib.Path(str(salida.with_suffix("")) + "_cortes.txt").write_text("\n".join(rep_cortes) + "\n", encoding="utf-8")
    from collections import Counter
    print("CORTES:", dict(Counter(x.split()[0] + (" " + x.split()[1] if x.startswith("EN ") else "") for x in rep_cortes)))
pathlib.Path(str(salida.with_suffix("")) + "_cues.txt").write_text("\n".join(txt_cues + ["", "AVISOS DE ALINEACION:"] + informe) + "\n", encoding="utf-8")

import shutil
origen_fuente = pathlib.Path(a.fuente or "C:/Windows/Fonts") / a.fontfile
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
