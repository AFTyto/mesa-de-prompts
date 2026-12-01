"""Genera el SRT de subtitulos de una secuencia juntando (1) la transcripcion exportada de Premiere (voces diegeticas, JSON con segments/words en segundos de la secuencia)
y (2) la voz en off, con los tiempos por palabra de cada WAV (stt_palabras.py) llevados a la secuencia segun donde esta cada trozo de clip.
uso (desde la raiz del repo): python herramientas/premiere/subs_desde_transcripcion.py <transcripcion.json> <vo_palabras.json> <vo_clips.json> <salida.srt> [--palabras=3] [--chars=24]
vo_clips.json = {"nombre.wav": [[inicio_en_secuencia, in_point_en_wav, out_point_en_wav], ...]}  (un trio por cada trozo del clip en la timeline)
Reglas: donde la voz en off va por encima de una voz diegetica se subtitula SOLO la VO (se descartan las palabras diegeticas que caen dentro del tramo de la VO).
Los subtitulos siguen al audio, no al guion: solo se corrigen nombres propios mal transcritos (Mari, Lety, Ximena, Rosy, Selvia, tes) y unas pocas palabras claras (lista CORR).
Regla de conectores: un subtitulo nunca acaba en articulo, preposicion, conjuncion, pronombre atono ni ", y"; esas palabras van con la frase que introducen (ver CONECTORES).
Salida: SRT en UTF-8 con BOM y CRLF, en mayusculas, de 1 a 3 palabras por cue (4 si hay que arrastrar un conector), con los tiempos de las palabras. Imprime un resumen y las palabras diegeticas descartadas."""
import json
import re
import sys
from pathlib import Path

tr_f, vo_f, cl_f, out = (Path(a) for a in sys.argv[1:5])
op = lambda n, d: next((int(a.split("=", 1)[1]) for a in sys.argv if a.startswith(n + "=")), d)
MAXP, MAXC = op("--palabras", 3), op("--chars", 24)

NOMBRES = {"marie": "Mari", "mary": "Mari", "maria": "Mari", "maría": "Mari", "leti": "Lety", "rossi": "Rosy", "jimena": "Ximena", "salvia": "Selvia", "silvia": "Selvia", "selva": "Selvia", "test": "tés"}
RISAS = re.compile(r"^(ja|je|ji|jo|ju)+[.!]*$", re.I)


def limpia(t):
    return re.sub(r"[^\wáéíóúüñ]", "", t.lower())


def corrige(pal):
    """pal = lista de dicts {t, s, e, g}. Devuelve la lista con correcciones de texto (sin tocar tiempos)."""
    res, i = [], 0
    while i < len(pal):
        w = dict(pal[i])
        base = limpia(w["t"])
        sig = limpia(pal[i + 1]["t"]) if i + 1 < len(pal) else ""
        prev = limpia(res[-1]["t"]) if res else ""
        pre, suf = re.match(r"^([¿¡]*)", w["t"]).group(1), re.search(r"([.,;:!?]*)$", w["t"]).group(1)
        if base in NOMBRES:
            w["t"] = pre + NOMBRES[base] + suf
        elif base == "y" and sig == "sé":  # "hace dos años y sé exactamente" -> hice
            w["t"] = "hice"
            w["e"] = pal[i + 1]["e"]
            i += 1
        elif base == "hoy" and prev == "todavía":
            w["t"] = "hay" + suf
        elif base == "sale" and prev == "ma":
            w["t"] = "sal" + suf
            res[-1]["t"] = res[-1]["t"].rstrip(".,") + ","
        elif base == "jordan" and sig == "hizo":
            w["t"] = "Yo"
            pal[i + 1]["t"] = "organizo"
        elif base == "está" and sig == "durmiendo":
            w["t"] = "¿estás"
        elif base == "me" and prev == "mentí" or (base == "me" and pre and prev == "mentí"):
            w["t"] = "Me"
        if "$" in w["t"]:
            w["t"] = w["t"].replace("$", "pesos")
        res.append(w)
        i += 1
    for k, w in enumerate(res):  # ajustes de puntuacion
        if w["t"].endswith("contigo?"):
            w["t"] = "contigo."
        if k and limpia(res[k - 1]["t"]) == "mari" and w["t"].lower().startswith("¿estás"):
            res[k - 1]["t"] = "Mari,"
    return res


# --- voz en off: tiempos de WAV -> tiempos de secuencia
vo_pal = json.loads(vo_f.read_text(encoding="utf-8-sig"))
vo_clips = json.loads(cl_f.read_text(encoding="utf-8-sig"))
vo_words, vo_iv = [], []
for fich, trozos in vo_clips.items():
    ws = vo_pal.get(fich)
    if not isinstance(ws, list):
        print("sin palabras para", fich)
        continue
    mapped = []
    for w in ws:
        m = (w["start"] + w["end"]) / 2
        for ini, ip, op_ in trozos:
            if ip - 0.02 <= m < op_ + 0.02:
                mapped.append({"t": w["text"], "s": ini + (w["start"] - ip), "e": ini + (w["end"] - ip), "g": "vo:" + fich})
                break
    mapped = corrige(mapped)
    vo_words += mapped
    if mapped:
        vo_iv.append((min(w["s"] for w in mapped), max(w["e"] for w in mapped), fich))

# --- diegetica: JSON de Premiere
d = json.loads(tr_f.read_text(encoding="utf-8-sig"))
dig, desc = [], []
for si, seg in enumerate(d["segments"]):
    pal = [{"t": w["text"], "s": w["start"], "e": w["start"] + w["duration"], "g": f"d:{si}"} for w in seg.get("words", []) if w.get("type") == "word" and not RISAS.match(w["text"].strip())]
    pal = corrige(pal)
    if not pal:
        continue
    s0, e0 = min(w["s"] for w in pal), max(w["e"] for w in pal)
    solape = max([min(e0, b) - max(s0, a) for a, b, _ in vo_iv] + [0])
    if solape >= 0.25:  # la frase diegetica se pisa de verdad con una VO: se subtitula solo la VO (se descarta la frase entera)
        desc += pal
    else:
        dig += pal

todas = sorted(vo_words + dig, key=lambda w: w["s"])

# REGLA (Anton, 20 nov 2026): un conector va con la frase que introduce. Un subtitulo nunca acaba en articulo, preposicion, conjuncion, pronombre atono o "no/muy",
# ni en ", y": esas palabras pasan al subtitulo siguiente. Tampoco se parte "noventa | y cinco" (decena + y + unidad).
CONECTORES = set("""el la los las un una unos unas lo al del a ante bajo con contra de desde en entre hacia hasta para por segun sin sobre tras
y e o u ni pero que como porque si aunque cuando donde mientras pues mi tu su mis tus sus me te se le les nos no muy tan este esta ese esa estos estas esos esas todo toda todos todas""".split())
DECENAS = {"veinte", "treinta", "cuarenta", "cincuenta", "sesenta", "setenta", "ochenta", "noventa"}


def sin_acentos(t):
    return limpia(t).translate(str.maketrans("áéíóú", "aeiou"))


def es_conector(t):
    return sin_acentos(t) in CONECTORES and not re.search(r"[.?!]$", t.strip())


def no_romper(ultima, w):
    return sin_acentos(ultima["t"]) in DECENAS and sin_acentos(w["t"]) == "y"


cues, cur = [], []


def cierra():
    global cur
    if cur:
        cues.append([cur[0]["s"], cur[-1]["e"], " ".join(w["t"].strip() for w in cur if w["t"].strip()).upper(), cur[0]["g"]])
    cur = []


for k, w in enumerate(todas):
    sig = todas[k + 1] if k + 1 < len(todas) else None
    if cur and (w["g"] != cur[-1]["g"] or w["s"] - cur[-1]["e"] > 0.55 or len(cur) >= MAXP or len(" ".join(x["t"] for x in cur + [w])) > MAXC or re.search(r"[.?!]$", cur[-1]["t"])):
        fin_frase = bool(re.search(r"[.?!]$", cur[-1]["t"])) or w["g"] != cur[-1]["g"]
        if not fin_frase and no_romper(cur[-1], w) and len(cur) < MAXP + 2:
            cur.append(w)
            continue
        acarreo = []
        if not fin_frase:  # los conectores del final pasan al subtitulo siguiente
            while len(cur) > 1 and es_conector(cur[-1]["t"]):
                acarreo.insert(0, cur.pop())
        cierra()
        cur = acarreo
    cur.append(w)
cierra()
# evita cues de una sola palabra pegados al anterior del mismo grupo
fin = []
for c in cues:
    if fin and len(c[2].split()) == 1 and fin[-1][3] == c[3] and len(fin[-1][2].split()) < MAXP + 1 and c[0] - fin[-1][1] < 0.4 and not re.search(r"[.?!]$", fin[-1][2]) and len(fin[-1][2]) + len(c[2]) < MAXC + 6:
        fin[-1][1], fin[-1][2] = c[1], fin[-1][2] + " " + c[2]
    else:
        fin.append(c)
cues = fin
for i, c in enumerate(cues):  # duracion minima y sin solapes
    sig = cues[i + 1][0] if i + 1 < len(cues) else 1e9
    c[1] = min(max(c[1], c[0] + 0.3), sig - 0.04) if sig - c[0] > 0.34 else c[1]
    if sig - c[1] < 0.35 and sig - c[1] > 0.04 and cues[i + 1][3] == c[3]:
        c[1] = sig - 0.04


def tc(s):
    ms = int(round(max(s, 0) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


txt = "".join(f"{i}\n{tc(a)} --> {tc(b)}\n{t}\n\n" for i, (a, b, t, _) in enumerate(cues, 1))
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(b"\xef\xbb\xbf" + txt.replace("\n", "\r\n").encode("utf-8"))
print(f"{len(vo_words)} palabras de VO | {len(dig)} diegeticas | {len(desc)} diegeticas descartadas por VO -> {len(cues)} cues -> {out}")
for a, b, f in vo_iv:
    print(f"VO {f}: {a:.2f}-{b:.2f}")
print("descartadas:", " ".join(f"{w['t']}@{w['s']:.1f}" for w in desc))
