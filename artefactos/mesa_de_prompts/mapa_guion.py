r"""Mesa de prompts - MAPA GUION -> CORTES: escribe mapa_guion_cortes.json (lo que espera
arco_gemini.py, preparar_clips.py y sembrar_*) a partir del .srt del original y de cortes_premiere.json.

Por que existe: los cortes ya estan (cortes_premiere.json) y la transcripcion con tiempos tambien
(.srt del ASR). Lo que falta es unirlos: que frase cae en cada toma, con el texto original y el
nuestro. Se hace por palabra proporcional al tiempo del ASR, asi un corte que parte una frase queda
reflectado en las dos tomas (con solape).

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_guion.py --srt REF\V28_transcripcion_original.srt
    ... [--cortes cortes_premiere.json] [--csv REF\V28_mapa_frases.csv] [--tipo "con personajes"]
    ... --csv con columnas n,original,nuestro (la columna nuestra es OPCIONAL: sin csv se numeran
        solo las frases del srt y se deja 'nuestro' vacio para rellenarlo a mano).
    ... --tipo: valor fijo para TODAS las tomas (se corrige a mano tras ver la hoja de contactos).
Sin dependencias (stdlib). No llama a la nube ni usa GPU.
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import csv
import json
import pathlib
import re

ap = argparse.ArgumentParser()
ap.add_argument("--srt", required=True)
ap.add_argument("--cortes", default="cortes_premiere.json")
ap.add_argument("--csv", help="tabla n,original,nuestro con el texto nuestro del guion")
ap.add_argument("--out", default="mapa_guion_cortes.json")
ap.add_argument("--tipo", default="sin clasificar", help="valor de 'tipo' para todas las tomas")
a = ap.parse_args()
PROY = pathlib.Path(".").resolve()


def ts(t):
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s.replace(",", "."))


def lee_srt(p):
    txt = pathlib.Path(p).read_text(encoding="utf-8-sig")
    cues = []
    for blk in re.split(r"\n\s*\n", txt.strip()):
        lines = [l.strip() for l in blk.splitlines() if l.strip()]
        if len(lines) < 2:
            continue
        mt = re.search(r"(\d\d:\d\d:\d\d[,.]\d+)\s*-->\s*(\d\d:\d\d:\d\d[,.]\d+)", blk)
        if not mt:
            continue
        text = " ".join(l for l in lines[1:] if not re.match(r"^\[|\d\d:\d\d", l)).strip()
        if not text:
            continue
        cues.append({"ini": ts(mt.group(1)), "fin": ts(mt.group(2)), "text": text})
    cues.sort(key=lambda c: c["ini"])
    return cues


def palabras(c):
    """una entrada por palabra, con su tiempo (reparto proporcional del ASR)"""
    dur = max(0.001, c["fin"] - c["ini"])
    ws = c["text"].split()
    return [{"w": w, "t": c["ini"] + dur * i / max(1, len(ws))} for i, w in enumerate(ws)]


def lee_csv(p):
    our = {}
    with open(p, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            n = int(row["n"])
            our[n] = (row.get("original") or "").strip(), [x for x in (row.get("nuestro") or "").split("||") if x.strip()]
    return our


def main():
    cues = lee_srt(a.srt)
    if not cues:
        raise SystemExit("el .srt no da ninguna linea con tiempos")
    cuts = json.loads((PROY / a.cortes).read_text(encoding="utf-8"))
    inicios = list(cuts["inicios"]) + [float(cuts["fin"])]
    our = lee_csv(a.csv) if a.csv else {}

    # el ASR parte una frase en dos cues cuando el subtitulo del anuncio corta antes de tiempo.
    # Se vuelven a unir: si el cue anterior no cierra frase y el hueco es corto.
    merged = []
    for c in cues:
        prev = merged[-1] if merged else None
        if prev and not re.search(r"[.!?\u00bf\u00a1]$", prev["text"]) and c["ini"] - prev["fin"] <= 1.2:
            prev["text"] += " " + c["text"]
            prev["fin"] = c["fin"]
        else:
            merged.append(dict(c))
    if len(merged) != len(cues):
        print(f"unidas {len(cues) - len(merged)} cues partidas por el ASR: {len(cues)} -> {len(merged)} frases")

    frases = []  # frase n -> ini, fin, original, palabras con su tiempo
    for i, c in enumerate(merged, start=1):
        frases.append({"n": i, "ini": c["ini"], "fin": c["fin"], "palabras": palabras(c),
                       "original": c["text"]})
    if our:
        if len(our) == len(frases):
            for fr in frases:  # misma cuenta: numeracion directa, sin depender del texto
                fr["csv"] = our[fr["n"]][1]
        else:
            print(f"AVISO: el csv trae {len(our)} lineas y el srt {len(frases)} -> se empareja por texto; revisa la tabla.")

    mapa = []
    for i in range(len(inicios) - 1):
        ini, fin = float(inicios[i]), float(inicios[i + 1])
        t = f"T{i + 1:02d}"
        entries = []
        for fr in frases:
            ws = [p for p in fr["palabras"] if ini <= p["t"] < fin]
            if not ws:
                continue
            head = re.sub(r"\s+", " ", " ".join(p["w"] for p in ws)).strip()
            src = fr.get("csv")
            if src is None:
                kl = re.sub(r"[^a-z0-9]+", "", fr["original"].lower())
                cand = [n for n, (o, _) in our.items()
                        if o and re.sub(r"[^a-z0-9]+", "", o.lower()) == kl]
                src = our[cand[0]][1] if cand else []
            orig_full = fr["original"]
            for n, (o, _) in our.items():
                if o and re.sub(r"[^a-z0-9]+", "", o.lower()) == re.sub(r"[^a-z0-9]+", "", orig_full.lower()):
                    orig_full = o.strip()
                    break
            entries.append({"n": fr["n"], "solape_s": 0, "original": head, "nuestro": src,
                            "frase_completa": orig_full if head != orig_full else None})
        entries = [e for e in entries if e["original"]]
        mapa.append({"corte": t, "ini": round(ini, 3), "fin": round(fin, 3),
                    "dur": round(fin - ini, 3), "tipo": a.tipo, "frases": entries})

    (PROY / a.out).write_text(json.dumps(mapa, ensure_ascii=False, indent=1), encoding="utf-8")
    cub = sum(len(m["frases"]) for m in mapa)
    vac = [m["corte"] for m in mapa if not m["frases"]]
    print(f"frases del srt: {len(frases)}   tomas: {len(mapa)}   entradas: {cub}")
    print("sin texto:", vac or "ninguna")
    print("nuestro vacío:", sum(1 for m in mapa for f in m["frases"] if not f["nuestro"]), "de", cub)
    print("-- comprobacion rapida (inicio / dur / nºs de frase) --")
    for m in mapa:
        print(f"  {m['corte']} {m['ini']:6.2f} +{m['dur']:4.1f}  frases {[f['n'] for f in m['frases']] or '-'}")
    print(f"\nescrito: {a.out}")


if __name__ == "__main__":
    main()
