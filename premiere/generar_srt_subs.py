"""Convierte una lista de lineas con tiempos en un .srt de subtitulos cortos (estilo del original: mayusculas, 2-3 palabras por cue, una sola linea), listo para importar en Premiere.
uso (desde la raiz del repo): python herramientas/premiere/generar_srt_subs.py <lineas.json> <salida.srt> [--palabras=3] [--chars=22]
lineas.json = [[inicio_s, fin_s, "texto"], ...]  (segundos de la secuencia; el texto es lo que se oye, tal cual)
Cada linea se parte en trozos de como mucho --palabras palabras y --chars caracteres; el tiempo de la linea se reparte entre los trozos en proporcion a sus caracteres (minimo 0,3 s).
Si dos lineas se solapan, se recorta el final de la anterior (el SRT de Premiere va en una sola pista). El .srt sale en UTF-8 con BOM y CRLF.
Los tiempos son orientativos: el editor los corrige a mano en Premiere."""
import json
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
op = lambda n, d: next((int(a.split("=", 1)[1]) for a in sys.argv if a.startswith(n + "=")), d)
MAXP, MAXC = op("--palabras", 3), op("--chars", 22)
lin = sorted(json.loads(src.read_text(encoding="utf-8-sig")), key=lambda l: l[0])
for a, b in zip(lin, lin[1:]):
    if b[0] < a[1]:
        a[1] = max(a[0] + 0.3, b[0] - 0.04)
        if b[0] < a[1]:
            b[0] = a[1] + 0.04


def trozos(texto):
    res, cur = [], []
    for w in texto.upper().split():
        if cur and (len(cur) >= MAXP or len(" ".join(cur + [w])) > MAXC):
            res.append(" ".join(cur))
            cur = []
        cur.append(w)
    if cur:
        if res and len(cur) == 1 and len(res[-1].split()) < MAXP + 1 and len(res[-1]) + len(cur[0]) < MAXC + 6:
            res[-1] += " " + cur[0]
        else:
            res.append(" ".join(cur))
    return res


def tc(s):
    ms = int(round(s * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


cues = []
for ini, fin, texto in lin:
    tr = trozos(texto)
    pesos = [len(t) for t in tr]
    dur = max(fin - ini, 0.3 * len(tr))
    t = ini
    for tx, p in zip(tr, pesos):
        d = max(0.3, dur * p / sum(pesos))
        cues.append([t, t + d, tx])
        t += d
txt = "".join(f"{i}\n{tc(a)} --> {tc(b)}\n{tx}\n\n" for i, (a, b, tx) in enumerate(cues, 1))
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(b"\xef\xbb\xbf" + txt.replace("\n", "\r\n").encode("utf-8"))
print(len(lin), "lineas ->", len(cues), "cues ->", out)
