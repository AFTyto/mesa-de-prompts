"""Genera el SRT de subtitulos de una secuencia desde UNA transcripcion de Premiere (JSON segments/words, voz en off y dialogo juntos) cortando POR SENTIDO.
Reglas: conocimiento/formacion/SEGMENTACION-SUBTITULOS.md (guia de segmentacion) y la regla del conector (rules/video/subtitulos.md, memoria regla-subtitulos-conectores).
uso (desde la raiz del repo): python herramientas/premiere/subs_por_sentido.py <config.json>
config.json = {"transcripcion": "<json de Premiere>", "salida": "<salida.srt>", "informe": "<informe.txt>", "esperado": "<correcciones.json, opcional>"}
esperado.json = lista de grupos; cada grupo es la lista de cues EXACTOS que debe haber (lo corregido a mano por el usuario). Cada grupo se alinea con las palabras de la
transcripcion (numeros y cifras se comparan en palabras) y toma sus tiempos; las palabras que el audio no trae se insertan interpolando el tiempo. Lo que no esta en
ningun grupo se corta con un optimizador por sentido: 2-6 palabras por cue (ideal 3-4), nunca acaba en articulo, numero ni decena+y, evita acabar en conjuncion,
pronombre atono o preposicion, prefiere cortar tras coma y ANTES de preposicion/conjuncion/que, maximo ~30 caracteres.
Los subtitulos siguen al audio: solo se corrigen nombres propios, numeros (ver NUMEROS) y unas pocas palabras claras mal transcritas.
Salida: SRT UTF-8 con BOM y CRLF en mayusculas, un cue por linea; informe con cada grupo fijo, los cues optimizados y los avisos."""
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path

cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
RISAS = re.compile(r"^(ja|je|ji|jo|ju)+[.!]*$", re.I)


def nrm(t):
    s = unicodedata.normalize("NFD", t.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9:]", "", s)


UNI = ("cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis diecisiete dieciocho diecinueve veinte "
       "veintiuno veintidos veintitres veinticuatro veinticinco veintiseis veintisiete veintiocho veintinueve").split()
DEC = {3: "treinta", 4: "cuarenta", 5: "cincuenta", 6: "sesenta", 7: "setenta", 8: "ochenta", 9: "noventa"}


def num_words(n):
    if n < 30:
        return [UNI[n]]
    d, u = divmod(n, 10)
    return [DEC[d]] if u == 0 else [DEC[d], "y", UNI[u]]


def expande(tok):
    """token normalizado -> lista de tokens (cifras a palabras, para comparar 30 con treinta, 10:40 con diez cuarenta...)"""
    if re.fullmatch(r"\d{1,2}", tok):
        return num_words(int(tok))
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", tok)
    if m:
        return num_words(int(m.group(1))) + num_words(int(m.group(2)))
    if tok == "2000":
        return ["dos", "mil"]
    m = re.fullmatch(r"(\d{1,2})000", tok)
    if m:
        return num_words(int(m.group(1))) + ["mil"]
    return [tok] if tok else []


# ---------------------------------------------------------------- 1. palabras de la transcripcion
d = json.loads(Path(cfg["transcripcion"]).read_text(encoding="utf-8-sig"))
pal = []
for seg in d["segments"]:
    for w in seg.get("words", []):
        if w.get("type") == "word" and w["text"].strip() and not RISAS.match(w["text"].strip()):
            pal.append({"t": w["text"].strip(), "s": w["start"], "e": w["start"] + w["duration"]})
pal.sort(key=lambda w: w["s"])

NOMBRES = {"marie": "Mari", "mary": "Mari", "maria": "Mari", "leti": "Lety", "rossi": "Rosy", "jimena": "Ximena", "salvia": "Selvia", "silvia": "Selvia", "selva": "Selvia",
           "celia": "Selvia", "shelby": "Selvia", "elvia": "Selvia", "aliexpress": "AliExpress", "ebay": "eBay", "test": "tés"}


def split_tok(w, partes):
    dd = (w["e"] - w["s"]) / len(partes)
    return [{"t": p, "s": w["s"] + k * dd, "e": w["s"] + (k + 1) * dd} for k, p in enumerate(partes)]


def corrige(pal):
    res, i, n = [], 0, len(pal)
    while i < n:
        w = dict(pal[i])
        base = nrm(w["t"])
        sig = nrm(pal[i + 1]["t"]) if i + 1 < n else ""
        sig2 = nrm(pal[i + 2]["t"]) if i + 2 < n else ""
        prev = nrm(res[-1]["t"]) if res else ""
        pre = re.match(r"^[¿¡]*", w["t"]).group(0)
        suf = re.search(r"[.,;:!?]*$", w["t"]).group(0)
        core = w["t"][len(pre):len(w["t"]) - len(suf)] if suf else w["t"][len(pre):]
        if i == 0 and base == "marie" and sig == "marie" and sig2 == "herrera":
            res += [{"t": "¿Mari?", "s": w["s"], "e": w["e"]}, {"t": "¿Mari", "s": pal[1]["s"], "e": pal[1]["e"]}, {"t": "Herrera?", "s": pal[2]["s"], "e": pal[2]["e"]}]
            i += 3
            continue
        if base in NOMBRES:
            w["t"] = pre + NOMBRES[base] + suf
        elif base == "y" and sig == "se" and sig2 == "exactamente":  # "hace dos anos y se exactamente" -> hice
            w["t"] = "hice"
            w["e"] = pal[i + 1]["e"]
            i += 1
        elif base == "ay" and prev == "oferta":  # V606 (VO a gritos): el "hoy" gritado se transcribe como "¡Ay!"
            w["t"] = "hoy?"
        elif base == "hay" and prev == "pidas":  # V606 H3: "hoy" transcrito como "hay"
            w["t"] = "hoy,"
        elif base == "hoy" and prev == "todavia":
            w["t"] = "hay" + suf
        elif base == "mas" and sig == "salen":
            w["t"] = "Ma,"
        elif base == "mas" and sig == "te" and "¿" in pre:
            w["t"] = "Ma,"
        elif base == "salen" and sig == "la":
            res += split_tok(w, ["sal", "en"])
            i += 1
            continue
        elif base == "te" and sig == "pido" and "¿" in pre:
            w["t"] = "Te" + suf
        elif base == "semanas" and sig == "y" and prev == "seis":
            w["t"] = pre + core + "."
        elif base == "y" and prev == "semanas" and sig == "si":
            w["t"] = "¿Y" + suf
        elif base == "fue" and sig == "tu" and suf == ".":
            w["t"] = pre + core
        elif base == "cuerpo" and sig == "se" and sig2 == "llama":
            w["t"] = pre + core + "."
        elif base == "se" and prev == "cuerpo" and sig == "llama":
            w["t"] = "Se"
        elif base == "manana" and sig == "cancela":
            w["t"] = pre + core + "."
        elif base == "cancela" and prev == "manana":
            w["t"] = "Cancela" + suf
        elif base == "me" and prev == "menti":
            w["t"] = "Me" + suf
        elif w["t"].endswith("contigo?"):
            w["t"] = "contigo."
        elif "4.º" in w["t"]:
            w["t"] = "cuarto" + suf
        elif "$" in w["t"]:
            w["t"] = w["t"].replace("$", "pesos").strip()
        elif base == "lety" and suf == "?" and not pre:
            w["t"] = "¿Lety?"
        # NUMEROS (convencion de Anton, V561): la voz en off va en palabras; el dialogo y las fechas/anos/dias van en cifras
        elif base == "30" and sig == "anos" and prev not in ("son", "los", "pasado"):
            w["t"] = "treinta" + suf
        elif (base, sig) in (("40", "minutos"), ("14", "cosas"), ("11", "anos")) or (base == "20" and sig == "anos" and prev == "llevabamos"):
            w["t"] = {"40": "cuarenta", "14": "catorce", "11": "once", "20": "veinte"}[base] + suf
        elif base == "48":
            ps = split_tok(w, ["cuarenta", "y", "ocho"])
            ps[-1]["t"] += suf
            res += ps
            i += 1
            continue
        elif base == "95":
            ps = split_tok(w, ["noventa", "y", "cinco"])
            ps[-1]["t"] += suf
            res += ps
            i += 1
            continue
        res.append(w)
        i += 1
    return res


pal = corrige(pal)

# ---------------------------------------------------------------- 2. grupos fijados por el usuario
S_tok = []  # (token normalizado, indice de palabra)
for k, w in enumerate(pal):
    for t in expande(nrm(w["t"])):
        S_tok.append((t, k))

cues = []  # [inicio, fin, texto, origen]
consumed = set()
informe = []
grupos = json.loads(Path(cfg["esperado"]).read_text(encoding="utf-8-sig")) if cfg.get("esperado") else []
ptr = 0
for gi, grupo in enumerate(grupos, 1):
    F = []  # (palabra, indice de cue)
    for ci, c in enumerate(grupo):
        for p in c.split():
            F.append((p, ci))
    Ft, Fmap = [], []
    for fi, (p, _) in enumerate(F):
        for t in expande(nrm(p)):
            Ft.append(t)
            Fmap.append(fi)
    L = len(Ft)
    best = (-1, 0, None)
    for st in range(ptr, max(ptr + 1, len(S_tok) - 1)):
        win = [t for t, _ in S_tok[st:st + L + 3]]
        sm = difflib.SequenceMatcher(None, Ft, win, autojunk=False)
        sc = sum(b.size for b in sm.get_matching_blocks())
        if sc > best[0]:
            best = (sc, st, sm)
        if sc == L:
            break
    sc, st, sm = best
    if sc < 0.6 * L:
        informe.append(f"G{gi} SIN ALINEAR (coincide {sc}/{L}): {' / '.join(grupo)}")
        continue
    fw = {}  # palabra de F -> indice de palabra de la transcripcion
    matched_pos = []
    for b in sm.get_matching_blocks():
        for k in range(b.size):
            fi = Fmap[b.a + k]
            sw = S_tok[st + b.b + k][1]
            fw.setdefault(fi, sw)
            matched_pos.append(st + b.b + k)
    sw_all = sorted(fw.values())
    first_s, last_s = sw_all[0], sw_all[-1]
    ptr = max(matched_pos) + 1
    times = [None] * len(F)
    for fi, sw in fw.items():
        times[fi] = (pal[sw]["s"], pal[sw]["e"])
    ins = []
    k = 0
    while k < len(F):
        if times[k] is None:
            j = k
            while j < len(F) and times[j] is None:
                j += 1
            left = times[k - 1][1] if k > 0 else pal[first_s]["s"]
            right = times[j][0] if j < len(F) else pal[last_s]["e"]
            span = max(right - left, 0.3 * (j - k))  # una palabra que el audio no trae ocupa como minimo 0,3 s (si no, el cue se corta antes de que acabe la voz)
            for q in range(k, j):
                a = left + span * (q - k) / (j - k)
                times[q] = (a, a + span / (j - k))
                ins.append(F[q][0])
            k = j
        else:
            k += 1
    drop = [pal[x]["t"] for x in range(first_s, last_s + 1) if x not in set(fw.values())]
    consumed.update(range(first_s, last_s + 1))
    pos = 0
    for ci, c in enumerate(grupo):
        nw = len(c.split())
        ts = times[pos:pos + nw]
        pos += nw
        cues.append([min(a for a, _ in ts), max(b for _, b in ts), c, f"G{gi}"])
    informe.append(f"G{gi} OK {sc}/{L} t={cues[-len(grupo)][0]:.1f}s | insertadas: {' '.join(ins) or '-'} | descartadas del audio: {' '.join(drop) or '-'}")

# ---------------------------------------------------------------- 3. resto: corte por sentido
DET = set("el la los las un una unos unas mi tu su mis tus sus este esta ese esa estos estas esos esas al del".split())
NUMW = set(UNI) | set(DEC.values()) | {"mil", "cien"}
DECENAS = set(DEC.values())
PREP = set("de a en con por para sin sobre entre hasta desde hacia tras ante segun contra bajo".split())
CONJ = set("y e o u ni pero que como porque si aunque cuando mientras pues donde".split())
CLIT = set("me te se le lo nos les no muy tan".split())


def es_num(t):
    return bool(re.fullmatch(r"[\d:.]+", t)) or t in NUMW


def coste_corte(w, k, sig):
    """coste de cortar justo despues de w[k] (sig = palabra siguiente)"""
    u, v = nrm(w[k]["t"]), nrm(sig["t"])
    p = nrm(w[k - 1]["t"]) if k else ""
    if u in DET or es_num(u) or (u in DECENAS and v == "y") or (u == "y" and p in DECENAS):
        return 1e9
    c = 0.0
    if u in CONJ or u in CLIT:
        c += 6
    elif u in PREP:
        c += 2.2
    if w[k]["t"].endswith(","):
        c -= 2.5
    if v in PREP:
        c -= 1.2
    elif v in CONJ:
        c -= 1.0 if v != "que" else 1.5
    return c


COSTE_LEN = {1: 8.0, 2: 1.2, 3: 0.2, 4: 0.2, 5: 1.0, 6: 2.8}


def chunk(W):
    n = len(W)
    if n == 1:
        return [(0, 0)]
    INF = 1e9
    best = [INF] * (n + 1)
    best[n] = 0.0
    nxt = [None] * (n + 1)
    for i in range(n - 1, -1, -1):
        for j in range(i, min(n, i + 6)):
            txt = " ".join(x["t"] for x in W[i:j + 1])
            if len(txt) > 34:
                break
            c = COSTE_LEN[j - i + 1] + (4 if len(txt) > 30 else 0) + (1.5 if W[j]["e"] - W[i]["s"] > 4.5 else 0)
            if j < n - 1:
                c += coste_corte(W, j, W[j + 1])
            tot = c + best[j + 1]
            if tot < best[i]:
                best[i], nxt[i] = tot, j
    out, i = [], 0
    while i < n:
        j = nxt[i] if nxt[i] is not None else i
        out.append((i, j))
        i = j + 1
    return out


rest = [k for k in range(len(pal)) if k not in consumed]
runs, cur = [], []
for k in rest:
    if cur and (k != cur[-1] + 1 or pal[k]["s"] - pal[cur[-1]]["e"] > 0.6 or re.search(r"[.?!]$", pal[cur[-1]]["t"])):
        runs.append(cur)
        cur = []
    cur.append(k)
if cur:
    runs.append(cur)
for r in runs:
    W = [pal[k] for k in r]
    for a, b in chunk(W):
        cues.append([W[a]["s"], W[b]["e"], " ".join(x["t"] for x in W[a:b + 1]), "auto"])  # minusculas normales (regla de Anton 25 nov 2026): mayuscula solo tras punto/parrafo/nombre propio

# ---------------------------------------------------------------- 4. tiempos y salida
cues.sort(key=lambda c: c[0])
for i, c in enumerate(cues):
    sig = cues[i + 1][0] if i + 1 < len(cues) else 1e9
    c[1] = max(c[1], c[0] + 0.3)
    if sig - c[0] > 0.34:
        c[1] = min(c[1], sig - 0.04)
        if sig - c[1] < 0.35:  # sin huecos pequenos entre subtitulos
            c[1] = sig - 0.04


def tc(s):
    ms = int(round(max(s, 0) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


txt = "".join(f"{i}\n{tc(a)} --> {tc(b)}\n{t}\n\n" for i, (a, b, t, _) in enumerate(cues, 1))
out = Path(cfg["salida"])
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(b"\xef\xbb\xbf" + txt.replace("\n", "\r\n").encode("utf-8"))

avisos = []
FIN_MAL = DET | PREP | CONJ | CLIT
for i, (a, b, t, o) in enumerate(cues, 1):
    ps = t.split()
    ultima = nrm(ps[-1])
    flags = []
    if ultima in DET:
        flags.append("acaba en articulo")
    elif o == "auto" and ultima in FIN_MAL and not re.search(r"[.?!,]$", ps[-1]):
        flags.append("acaba en conector/preposicion")
    if b - a < 0.4:  # los cues cortos son normales (voz rapida); solo se avisa de los casi instantaneos
        flags.append(f"dura {b - a:.2f}s")
    if b - a > 6:
        flags.append(f"dura {b - a:.1f}s")
    if len(ps) > 6:
        flags.append(f"{len(ps)} palabras")
    if flags:
        avisos.append(f"cue {i} [{o}] {tc(a)} '{t}': " + ", ".join(flags))
lin = [f"{len(cues)} cues ({sum(1 for c in cues if c[3] != 'auto')} de grupos fijados, {sum(1 for c in cues if c[3] == 'auto')} cortados por sentido) -> {out}", ""]
lin += informe + ["", "CUES CORTADOS POR SENTIDO (revisar):"]
lin += [f"{tc(a)} {t}" for a, b, t, o in cues if o == "auto"]
lin += ["", f"AVISOS ({len(avisos)}):"] + avisos
Path(cfg["informe"]).write_text("\n".join(lin) + "\n", encoding="utf-8-sig")
print(len(cues), "cues ->", out, "| avisos:", len(avisos))
