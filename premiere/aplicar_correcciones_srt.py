"""Aplica a un SRT SOLO las correcciones de corte que da el usuario ("Dice: A / B / C" -> "Debe decir: X / Y / Z", cada "/" es un cambio de cue) y no toca nada mas.
uso (desde la raiz del repo): python herramientas/premiere/aplicar_correcciones_srt.py <config.json>
config.json = {"srt": "<entrada.srt>", "correcciones": "<correcciones.json>", "salida": "<salida.srt>", "informe": "<informe.txt>"}
correcciones.json = [{"t": "0:15", "dice": "A / B / C", "debe": "X / Y / Z"}, ...]   (t = minuto aproximado del video, solo para elegir entre grupos repetidos)
Para cada grupo busca en el SRT los cues consecutivos cuyo texto (sin puntuacion) coincide con "dice", el mas cercano a t. Si lo encuentra los sustituye por los cues de "debe"
repartiendo los tiempos por palabra dentro del tramo original (el primer cue empieza donde empezaba el primero y el ultimo acaba donde acababa el ultimo).
Si "dice" no esta pero "debe" ya esta tal cual, lo da por hecho. Los cues que no estan en ningun grupo se copian identicos (tiempos y texto).
Salida: SRT UTF-8 con BOM y CRLF renumerado, e informe con lo aplicado, lo que ya estaba y lo que no se encontro."""
import difflib
import json
import re
import sys
from pathlib import Path

cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
grupos = json.loads(Path(cfg["correcciones"]).read_text(encoding="utf-8-sig"))


def tk(s):
    return re.findall(r"[0-9A-ZÁÉÍÓÚÜÑ]+(?::[0-9]+)?", s.upper())


def a_seg(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def tc(s):
    ms = int(round(max(s, 0) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


txt = Path(cfg["srt"]).read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
cues = []  # [inicio, fin, texto]
for b in re.split(r"\n\s*\n", txt.strip()):
    ls = [l for l in b.split("\n")]
    k = 1 if re.fullmatch(r"\d+", ls[0].strip()) else 0
    m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", ls[k])
    if not m:
        continue
    cues.append([a_seg(*m.groups()[:4]), a_seg(*m.groups()[4:]), " ".join(x.strip() for x in ls[k + 1:] if x.strip())])
n_ini = len(cues)
VENTANA = 8.0  # segundos de margen entre el minuto de la nota y el cue encontrado


def segundos(t):
    mm, ss = t.split(":")
    return int(mm) * 60 + int(ss)


def busca_dice(partes, t):
    D = [x for p in partes for x in tk(p)]
    cand = []
    for i in range(len(cues)):
        acc = []
        for j in range(i, min(len(cues), i + len(partes) + 3)):
            acc += tk(cues[j][2])
            if len(acc) >= len(D):
                if acc == D:
                    cand.append((abs(cues[i][0] - t), i, j))
                break
    cand = [c for c in cand if c[0] <= VENTANA]
    return min(cand) if cand else None


def busca_debe(partes, t):
    est = [tk(p) for p in partes]
    cand = []
    for i in range(len(cues) - len(partes) + 1):
        if all(tk(cues[i + k][2]) == est[k] for k in range(len(partes))):
            cand.append((abs(cues[i][0] - t), i))
    cand = [c for c in cand if c[0] <= VENTANA]
    return min(cand) if cand else None


def reparte(viejos, partes):
    """viejos = cues [ini, fin, texto]; partes = textos nuevos. Devuelve los cues nuevos con tiempos por palabra."""
    ow = []  # (clave, inicio, fin)
    for s, e, tx in viejos:
        ws = tx.split()
        tot = sum(len(w) + 1 for w in ws)
        acc = 0
        for w in ws:
            a = s + (e - s) * acc / tot
            acc += len(w) + 1
            ow.append((" ".join(tk(w)), a, s + (e - s) * acc / tot))
    nw = [(w, ci) for ci, p in enumerate(partes) for w in p.split()]
    kn = [" ".join(tk(w)) for w, _ in nw]
    sm = difflib.SequenceMatcher(None, [o[0] for o in ow], kn, autojunk=False)
    tiempos = [None] * len(nw)
    for b in sm.get_matching_blocks():
        for q in range(b.size):
            tiempos[b.b + q] = (ow[b.a + q][1], ow[b.a + q][2])
    k = 0
    while k < len(nw):
        if tiempos[k] is None:
            j = k
            while j < len(nw) and tiempos[j] is None:
                j += 1
            izq = tiempos[k - 1][1] if k else ow[0][1]
            der = tiempos[j][0] if j < len(nw) else ow[-1][2]
            sp = max(der - izq, 0)
            for q in range(k, j):
                a = izq + sp * (q - k) / (j - k)
                tiempos[q] = (a, a + sp / (j - k))
            k = j
        else:
            k += 1
    res, pos = [], 0
    for p in partes:
        nn = len(p.split())
        ts = tiempos[pos:pos + nn]
        pos += nn
        res.append([min(a for a, _ in ts), max(b for _, b in ts), p])
    res[0][0] = viejos[0][0]
    res[-1][1] = viejos[-1][1]
    for q in range(1, len(res)):  # sin solapes entre los cues nuevos
        if res[q][0] < res[q - 1][1]:
            res[q - 1][1] = res[q][0]
    return res


informe = []
for g in grupos:
    dice = [x.strip() for x in g["dice"].split("/")]
    debe = [x.strip() for x in g["debe"].split("/")]
    t = segundos(g["t"])
    r = busca_debe(debe, t)  # si ya esta como debe quedar, no se toca (ni los tiempos)
    if r:
        informe.append(f"YA ESTABA {g['t']} ({tc(cues[r[1]][0])}): {' / '.join(debe)}")
        continue
    r = busca_dice(dice, t)
    if r:
        _, i, j = r
        antes = " / ".join(c[2] for c in cues[i:j + 1])
        nuevos = reparte(cues[i:j + 1], debe)
        cues[i:j + 1] = nuevos
        informe.append(f"APLICADO {g['t']} ({tc(nuevos[0][0])}): {antes}  ->  {' / '.join(debe)}")
    else:
        informe.append(f"NO ENCONTRADO {g['t']}: dice = {g['dice']}")

out = Path(cfg["salida"])
out.parent.mkdir(parents=True, exist_ok=True)
s = "".join(f"{i}\n{tc(a)} --> {tc(b)}\n{x}\n\n" for i, (a, b, x) in enumerate(cues, 1))
out.write_bytes(b"\xef\xbb\xbf" + s.replace("\n", "\r\n").encode("utf-8"))
solapes = sum(1 for k in range(1, len(cues)) if cues[k][0] < cues[k - 1][1] - 0.001)
res = f"{n_ini} cues de entrada -> {len(cues)} de salida | solapes: {solapes} | aplicados: {sum(1 for l in informe if l.startswith('APLICADO'))}, ya estaban: {sum(1 for l in informe if l.startswith('YA'))}, no encontrados: {sum(1 for l in informe if l.startswith('NO'))}"
Path(cfg["informe"]).write_text(res + "\n\n" + "\n".join(informe) + "\n", encoding="utf-8-sig")
print(res)
