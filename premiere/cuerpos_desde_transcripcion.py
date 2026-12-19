"""Une el GUION con una transcripción palabra a palabra y saca los CUES de subtítulo con sus tiempos reales.

Para qué existe: el audio y el guion nunca salen idénticos (un `TRPV1` que suena «TRP uno», un «Selvia» que se oye
«Serbia», una palabra que el STT se salta). Este script **no cambia el texto**: el texto es el guion, partido en los
bloques que van a pantalla (1-2 líneas, como los muestra el original); los TIEMPOS son los de la transcripción. Cada cue
lleva el `cy` de su corte (el original sube y baja la caja: `subs/cy_por_corte.json`).

Ajusta (no opcional): si una palabra del guion no está en el audio se interpola entre las vecinas válidas y se AVISA con
lo que se oía en ese hueco, para comprobar si era el STT o falta en el montaje. Las palabras de la transcripción que
sobran se listan. Los subtítulos empiezan CON el audio: al fotograma, hacia arriba, nunca antes de la palabra. Después de
este script va `video/subs_cajas_original_mov.py` (pinta con estos tiempos). Si tus cues NO vienen ya separados por corte
(solo la transcripción), pasa antes `premiere/cortar_por_cortes.py`.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>/herramientas/premiere/cuerpos_desde_transcripcion.py \
        --guion-cortes subs/partido_guion.json --stt "I:/.../01_INSUMOS/V28_USA_ANTON.json" \
        --cortes subs/cortes_secuencia.json --cy subs/cy_por_corte.json \
        --salida subs/V28_USA_ANTON_cues.json --informe subs/V28_cues_INFORME.txt --fps 24

Entradas. `partido_guion.json` = {"T01": [["Que se tome esto", "con su café de la mañana"], ["y mira qué pasa."]]}:
los bloques, por corte, en el orden exacto en que van a pantalla. `cortes` = [{"id":"T01","ini":0,"fin":3.2917}] de la
secuencia. `stt` = export de Premiere (`segments[].words[] {text,start,duration}`, segundos de secuencia) o lista de
palabras {text,start,end}. Coste: 0 $."""
import argparse, difflib, json, math, pathlib, re, unicodedata

AP = argparse.ArgumentParser()
AP.add_argument("--guion-cortes", required=True, help="bloques de texto por corte (el guion partido)")
AP.add_argument("--stt", required=True, help="transcripción palabra a palabra (export de Premiere o ElevenLabs)")
AP.add_argument("--cortes", required=True, help="cortes de la secuencia: id, ini, fin en segundos de secuencia")
AP.add_argument("--cy", help="cy_por_corte.json {'T01': 0.78}. Sin él: 0.78 para todos")
AP.add_argument("--salida", required=True)
AP.add_argument("--informe")
AP.add_argument("--fps", type=float, default=24.0)
AP.add_argument("--min-len", dest="min_len", type=float, default=1.2,
                help="duración mínima de un bloque (por debajo parpadea). Se alarga dentro del corte si hace falta")

A = AP.parse_args()

norm = lambda s: re.sub(r"[^a-z0-9áéíóúüñ]", "", unicodedata.normalize("NFC", (s or "").lower()))
J = lambda p: json.loads(pathlib.Path(p).read_text(encoding="utf-8-sig"))


def pal(texto):
    """[(normalizado, texto_a_pintar)]: se pinta lo del guion, se busca por lo normalizado"""
    return [(norm(w), w) for w in re.findall(r"[^\s]+", texto) if norm(w)]


gu = J(A.guion_cortes)
stt_doc = J(A.stt)
corts = sorted((str(c["id"]), float(c["ini"]), float(c["fin"])) for c in J(A.cortes))
cy = J(A.cy) if A.cy else {}

words = []
if isinstance(stt_doc, dict) and "segments" in stt_doc:
    for s in stt_doc["segments"]:
        for w in (s.get("words") or []):
            words.append(dict(txt=norm(w["text"]), paint=w["text"], t0=float(w["start"]),
                              t1=float(w["start"] + w.get("duration", 0))))
else:
    for w in stt_doc:
        words.append(dict(txt=norm(w.get("text", "")), paint=w.get("text", ""), t0=float(w["start"]), t1=float(w["end"])))
words = sorted([w for w in words if w["txt"]], key=lambda w: w["t0"])

informe, avisos, cues = [], [], []
cid = 0
n_pal_total = 0
for idc, ini, fin in corts:
    bloques = gu.get(idc) or []
    if not bloques:
        avisos.append("AVISO: %s no tiene bloques en %s: se queda sin subtítulos" % (idc, A.guion_cortes))
        continue
    W = sorted([w for w in words if ini - 0.02 <= w["t0"] < fin - 0.02], key=lambda w: w["t0"])
    items = sum((pal(linea) for b_ in bloques for linea in (b_ if isinstance(b_, list) else [b_])), [])

    n_pal_total += len(items)
    gseq = [n for n, _ in items]
    aseq = [w["txt"] for w in W]
    sm = difflib.SequenceMatcher(a=gseq, b=aseq, autojunk=False)
    tmap, sobrantes = {}, []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                tmap[i1 + k] = W[j1 + k]["t0"]
        elif tag in ("replace", "delete"):
            for k in range(i2 - i1):
                tmap[i1 + k] = None
        if tag in ("insert", "replace"):
            sobrantes += [(W[j]["paint"], W[j]["t0"]) for j in range(j1, j2)]
    missing = [i for i in range(len(gseq)) if tmap.get(i) is None]
    validos = [i for i in range(len(gseq)) if tmap.get(i) is not None]
    for i in missing:
        prev = max([v for v in validos if v < i], default=None)
        nxt = min([v for v in validos if v > i], default=None)
        if prev is not None and nxt is not None:
            tmap[i] = tmap[prev] + (tmap[nxt] - tmap[prev]) * (i - prev) / (nxt - prev)
        elif prev is not None:
            tmap[i] = tmap[prev] + 0.30
        elif nxt is not None:
            tmap[i] = tmap[nxt] - 0.35
        else:
            tmap[i] = ini
    for i in missing:
        oido = " ".join(x["paint"] for x in W if abs(x["t0"] - tmap[i]) < 0.9) or "nada"
        msg = "EN %s el guion dice '%s' y el audio no lo tiene (en ese momento se oye: %s)" % (idc, items[i][1], oido)
        if msg not in informe:
            informe.append(msg)
    for (txt, t) in sobrantes:
        msg = "SOBRÓ en el audio de %s: '%s' a %.2f s (el guion no lo dice)" % (idc, txt, t)
        if msg not in informe:
            informe.append(msg)

    bloques_cut = []
    k = 0
    for b_ in bloques:
        lineas = b_ if isinstance(b_, list) else [b_]
        grupo = []
        for linea in lineas:
            pw = pal(linea)
            for n, paint in pw:
                if k >= len(gseq):
                    break
                t = tmap.get(k, ini)
                t = min(max(t, ini - 0.6), fin + 0.6)
                grupo.append((k, t, paint))
                k += 1
        if not grupo:
            continue
        # el bloque empieza con su primera palabra y se queda hasta la última + 0,35 s
        t0 = min(t for _, t, _ in grupo)
        t1 = max(t for _, t, _ in grupo) + 0.35
        t0, t1 = max(t0, ini), min(t1, fin)
        p0 = max(int(math.ceil(t0 * A.fps - 0.01)), int(math.ceil(ini * A.fps - 0.01)))
        p1 = min(int(math.floor(t1 * A.fps + 0.01)), int(math.floor(fin * A.fps + 0.01)))
        if p1 <= p0:
            avisos.append("AVISO %s: el bloque '%s' no cabe en su corte (%.2f-%.2f)" % (idc, " / ".join(lineas), t0, t1))
            continue
        bloques_cut.append(dict(p0=p0, p1=p1, hard=int(math.floor(fin * A.fps + 0.01)),
                                t1=t1, lineas=lineas, grupo=grupo))

    # un bloque de menos de --min-len parpadea (regla de subtítulos): se alarga dentro del corte,
    # sin pasar del límite del propio bloque ni del arranque del siguiente
    for bi, b_ in enumerate(bloques_cut):
        p0, p1, hard = b_["p0"], b_["p1"], b_["hard"]
        if (p1 - p0) / A.fps < A.min_len:
            tope = hard
            if bi + 1 < len(bloques_cut):
                tope = min(tope, bloques_cut[bi + 1]["p0"])
            p1b = min(int(math.floor(min(b_["t1"] + 0.9, fin) * A.fps + 0.01)), tope)
            if p1b > p1:
                avisos.append("AVISO %s: '%s' duraba %.2f s: se mantiene hasta %.2f s"
                             % (idc, " / ".join(b_["lineas"]), (p1 - p0) / A.fps, (p1b - p0) / A.fps))
                b_["p1"] = p1b
    for b_ in bloques_cut:
        cid += 1
        cues.append(dict(id=cid, cut=idc, ini=round(b_["p0"] / A.fps, 4), fin=round(b_["p1"] / A.fps, 4),
                         cy=float(cy.get(idc, 0.78)), lines=b_["lineas"],
                         words=[paint for _, _, paint in b_["grupo"]],
                         word_pts=[int(round(t * A.fps)) for _, t, _ in b_["grupo"]]))

prev_fin = 0.0
solapes = 0
for cu in cues:
    if cu["ini"] < prev_fin - 0.001:
        solapes += 1
        avisos.append("AVISO: '%s' empieza a %.3f, antes de acabar el anterior (%.3f): se solapan"
                     % (" / ".join(cu["lines"]), cu["ini"], prev_fin))
    prev_fin = max(prev_fin, cu["fin"])
cruces = sum(1 for cu in cues for c in corts if cu["ini"] < c[2] - 0.02 and cu["fin"] > c[1] + 0.02
             and cu["cut"] != c[0])

pts = {}
for cu in cues:
    for p in cu["word_pts"]:
        pts[p] = dict(cue=cu["id"], end=bool(p == cu["word_pts"][-1]))
doc = dict(src="guion (texto) + transcripcion (tiempos)", fps=A.fps, unidad="segundos de secuencia",
           cues=cues, pts={str(k): v for k, v in sorted(pts.items())})
out = pathlib.Path(A.salida)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")

cob = sum(len(c["words"]) for c in cues)
print("cues: %d   subtítulos: %d   palabras del guion: %d   con tiempo: %d (%.2f%%)"
      % (len(cues), sum(len(c["lines"]) for c in cues), n_pal_total, cob, 100.0 * cob / max(n_pal_total, 1)))
print("solapes: %d   cues que cruzan un corte: %d" % (solapes, cruces))
for a in avisos:
    print(a)
if A.informe:
    informe.append("TOTAL: guion %d palabras | cues %d | solapes %d | cruces de corte %d"
                   % (n_pal_total, len(cues), solapes, cruces))
    pathlib.Path(A.informe).write_text("\r\n".join(informe) + "\r\n", encoding="utf-8")
    print("informe: %s (%d notas)" % (A.informe, len(informe)))
