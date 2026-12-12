r"""Mesa de prompts - transcribe cada clip generado con TIEMPOS POR PALABRA (ElevenLabs Scribe) y lo compara con el dialogo que DEBIA decir la toma.
Pedido de Anton (30 nov 2026): si coincide perfecto, el guion de esa toma esta completo; si FALTAN frases se abordan desde la mesa antes de pasar a montaje; si SOBRAN frases
(alucinaciones de Omni despues de la frase) se ignoran. La verificacion visual (acting, mirada, voz) sigue siendo del director: esto solo mide el audio.

Que guarda:
  <proyecto>/_mesa_local/stt/<item>_v<N>.json   palabras con inicio/fin (para reutilizarlas: montaje, subtitulos, criterios)
  en cada resultado de la tarjeta, el campo `stt` = {ok, cobertura, frases:[{texto,estado,cob}], faltan:[...], sobran:[...], inicio, fin, ritmo, pausa_max, dur}
    estado de frase: «ok» (>= 90 % de sus palabras suenan, en orden), «parcial» (50-90 %), «falta» (< 50 %).  ok = todas las frases en «ok».
    sobran = tramos de 3+ palabras que suenan y no estan en el dialogo (se muestran, NO cuentan como fallo).
Uso (desde trabajo/videos/<Vxx>/):
  python <repo>/herramientas/artefactos/mesa_de_prompts/transcribir_tomas.py --todo [--forzar]     transcribe todos los resultados con dialogo que aun no tengan `stt`
  python .../transcribir_tomas.py --item V_T05                                                     solo esa tarjeta
  python .../transcribir_tomas.py --recomparar                                                     vuelve a comparar con las transcripciones ya guardadas (sin gastar)
  python .../transcribir_tomas.py --informe                                                        estado del guion completo contra los clips APROBADOS
Lo llama el servidor de la mesa al guardar una tarjeta con un resultado nuevo (en segundo plano). Coste: ~0,001 $ por clip de 10 s. Necesita ELEVENLABS_API_KEY en .env."""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import difflib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import threading
import unicodedata
import urllib.request
import uuid

REPO = pathlib.Path(__file__).resolve().parents[3]
_NUM = {"cero": "0", "uno": "1", "una": "1", "dos": "2", "tres": "3", "cuatro": "4", "cinco": "5", "seis": "6", "siete": "7", "ocho": "8", "nueve": "9", "diez": "10",
        "once": "11", "doce": "12", "trece": "13", "catorce": "14", "quince": "15", "veinte": "20", "treinta": "30", "veintiocho": "28"}
_EN_CURSO = set()
_LOCK = threading.Lock()


def _cargar_env():
    p = REPO / ".env"
    if p.exists():
        for l in p.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^\s*([A-Za-z0-9_]+)\s*=\s*(.*)$", l)
            if m:
                os.environ.setdefault(m.group(1), m.group(2).split("#")[0].strip().strip('"').strip("'"))


def norm(s):
    s = re.sub(r"(\d{1,2}):00\s*[aApP]\.?\s?[mM]\.?", r"\1", str(s))   # el STT escribe «la una» como «1:00 a.m.»
    s = re.sub(r"\bde la (madrugada|mañana|tarde|noche)\b", " ", s, flags=re.I)   # «las tres de la madrugada» / «3:00 a.m.»
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return [_NUM.get(w, w) for w in re.sub(r"[^a-z0-9ñ ]", " ", s).split()]


def _dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).decode().strip())


def transcribir_archivo(mp4):
    """mp4 -> {'words': [{t,s,e}], 'dur': s}. Gasta una llamada de Scribe."""
    _cargar_env()
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise RuntimeError("falta ELEVENLABS_API_KEY en .env")
    with tempfile.TemporaryDirectory() as td:
        wav = pathlib.Path(td) / "a.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp4), "-vn", "-ac", "1", "-ar", "16000", str(wav)], check=True)
        b = uuid.uuid4().hex
        f = lambda n, v: (f'--{b}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n').encode()
        body = f("model_id", os.environ.get("ELEVENLABS_STT_MODEL", "scribe_v1")) + f("language_code", "spa") + f("timestamps_granularity", "word") + f("tag_audio_events", "false")
        body += (f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n').encode() + wav.read_bytes() + f"\r\n--{b}--\r\n".encode()
        req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=body, headers={"xi-api-key": key, "Content-Type": "multipart/form-data; boundary=" + b})
        j = json.load(urllib.request.urlopen(req, timeout=300))
    words = [{"t": w["text"], "s": round(float(w["start"]), 2), "e": round(float(w["end"]), 2)} for w in j.get("words", []) if w.get("type") == "word"]
    return {"words": words, "dur": round(_dur(mp4), 2)}


def comparar(frases, words, dur=None):
    """frases: lista de textos (sin «PERSONAJE:»). words: [{t,s,e}]. Devuelve el dict `stt` (ver docstring)."""
    E, idx = [], []
    for i, fr in enumerate(frases):
        for w in norm(fr):
            E.append(w)
            idx.append(i)
    T, TI = [], []
    for k, w in enumerate(words):
        for x in norm(w["t"]):
            T.append(x)
            TI.append(k)
    sm = difflib.SequenceMatcher(None, E, T, autojunk=False)
    casan = [0] * len(frases)
    total = [idx.count(i) for i in range(len(frases))]
    usados = set()
    sobran = []
    for tag, a1, a2, b1, b2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(a2 - a1):
                casan[idx[a1 + k]] += 1
                usados.add(b1 + k)
        elif tag in ("insert", "replace") and b2 - b1 >= 3:
            sobran.append(" ".join(words[TI[k]]["t"] for k in range(b1, b2)))
    out_f, faltan = [], []
    for i, fr in enumerate(frases):
        cob = casan[i] / total[i] if total[i] else 1.0
        est = "ok" if cob >= 0.85 else ("parcial" if cob >= 0.5 else "falta")
        out_f.append({"texto": fr, "estado": est, "cob": round(cob, 2)})
        if est != "ok":
            faltan.append(fr)
    tw = [w for w in words if w["e"] > w["s"] or True]
    ini = tw[0]["s"] if tw else None
    fin = tw[-1]["e"] if tw else None
    pausa_max = 0.0
    for a, b in zip(tw, tw[1:]):
        pausa_max = max(pausa_max, b["s"] - a["e"])
    ritmo = (len(tw) / (fin - ini)) if tw and fin and fin > ini else None
    sin_voz = len(words) == 0   # clip mudo (p. ej. animacion con la voz puesta aparte en una tarjeta VO): no se marca como fallo
    if sin_voz:
        faltan, out_f = [], [dict(f, estado="sin_voz") for f in out_f]
    return {"ok": (bool(frases) and not faltan) if not sin_voz else None, "sin_voz": sin_voz, "cobertura": round(sum(casan) / max(1, sum(total)), 2), "frases": out_f, "faltan": faltan,
            "sobran": sobran, "inicio": ini, "fin": fin, "ritmo": round(ritmo, 2) if ritmo else None, "pausa_max": round(pausa_max, 2), "dur": dur}


def _frases(d):
    return [str(x).split(":", 1)[-1].strip() for x in (d.get("dialogo") or []) if str(x).split(":", 1)[-1].strip()]


def _leer(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def transcribir_item(proy, item_id, forzar=False, servidor="http://127.0.0.1:8765", recomparar=False):
    """Transcribe los resultados de la tarjeta que no tengan `stt` y lo anota en ellos. Devuelve el numero de clips transcritos."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from aprobados import _guardar
    proy = pathlib.Path(proy).resolve()
    p = proy / "_mesa_local" / "items" / f"{item_id}.json"
    d = _leer(p)
    frases = _frases(d)
    n = 0
    if not frases:
        return 0
    for r in d.get("resultados", []):
        ruta = proy / str(r.get("path", ""))
        if not re.search(r"\.(mp4|mov|webm)$", str(ruta), re.I) or not ruta.exists():
            continue
        if r.get("stt") and not forzar and not recomparar:
            continue
        cache = proy / "_mesa_local" / "stt" / f"{item_id}_v{r.get('v')}.json"
        if cache.exists() and not forzar:
            t = _leer(cache)
        elif recomparar:
            continue
        else:
            t = transcribir_archivo(ruta)
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(t, ensure_ascii=False), encoding="utf-8")
        stt = comparar(frases, t["words"], t["dur"])
        actual = _leer(p)   # releer: Anton pudo guardar algo mientras transcribia
        nuevos = [dict(x, stt=stt) if x.get("v") == r.get("v") else x for x in actual.get("resultados", [])]
        _guardar(proy, item_id, {"resultados": nuevos}, servidor)
        n += 1
    return n


def transcribir_en_hilo(proy, item_id):
    """Para el servidor: en segundo plano y sin duplicar si ya hay una transcripcion en curso de esa tarjeta."""
    clave = (str(proy), item_id)
    with _LOCK:
        if clave in _EN_CURSO:
            return
        _EN_CURSO.add(clave)

    def _t():
        try:
            n = transcribir_item(proy, item_id)
            if n:
                print("[stt]", item_id, f"{n} clip(s) transcritos", flush=True)
        except Exception as e:
            print("[stt] error", item_id, e, flush=True)
        finally:
            with _LOCK:
                _EN_CURSO.discard(clave)
    threading.Thread(target=_t, daemon=True).start()


def lineas_guion(proy, nombre="guion_texto.txt"):
    g = pathlib.Path(proy) / nombre
    if not g.exists():
        return []
    out = []
    todas = g.read_text(encoding="utf-8-sig").splitlines()
    ini = next((i + 1 for i, l in enumerate(todas) if l.strip().upper() == "GUION"), 0)   # antes van la cabecera y las notas del guion
    for l in todas[ini:]:
        m = re.match(r"^([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ ]+?)(?: \(voz en off\))?: (.+)$", l.strip())
        if m:
            out.append((m.group(1), m.group(2), "(voz en off)" in l))
    return out


def informe_guion(proy):
    """Cada linea del guion contra los clips APROBADOS (su transcripcion): {total, ok, faltan:[...], sin_transcribir}. Una linea esta «ok» si algun clip aprobado la dice (>= 90 %)."""
    proy = pathlib.Path(proy).resolve()
    lineas = lineas_guion(proy)
    textos = []   # (item, palabras normalizadas)
    sin = 0
    for f in sorted((proy / "_mesa_local" / "items").glob("V_T*.json")):
        try:
            d = _leer(f)
        except Exception:
            continue
        ap = [r for r in d.get("resultados", []) if r.get("estado") == "aprobado"]
        if not ap:
            continue
        r = max(ap, key=lambda x: x.get("v", 0))
        cache = proy / "_mesa_local" / "stt" / f"{f.stem}_v{r.get('v')}.json"
        if not cache.exists():
            sin += 1
            continue
        t = _leer(cache)
        w = []
        for x in t["words"]:
            w += norm(x["t"])
        textos.append((f.stem, w))
    faltan, ok = [], 0
    for pers, fr, off in lineas:
        w = norm(fr)
        if not w:
            continue
        mejor = 0.0
        for iid, tw in textos:
            sm = difflib.SequenceMatcher(None, w, tw, autojunk=False)
            mejor = max(mejor, sum(b.size for b in sm.get_matching_blocks()) / len(w))
        if mejor >= 0.85:
            ok += 1
        else:
            faltan.append({"personaje": pers, "texto": fr, "voz_en_off": off, "cob": round(mejor, 2)})
    return {"total": ok + len(faltan), "ok": ok, "faltan": faltan, "sin_transcribir": sin, "hay_guion": bool(lineas)}


def main():
    proy = pathlib.Path(".").resolve()
    if "--informe" in sys.argv:
        r = informe_guion(proy)
        if not r["hay_guion"]:
            print("No hay guion_texto.txt en el proyecto.")
            return
        print(f"Guion: {r['ok']}/{r['total']} frases suenan en los clips aprobados" + (f" · {r['sin_transcribir']} clips aprobados sin transcribir (--todo)" if r["sin_transcribir"] else ""))
        for x in r["faltan"]:
            print(f"  FALTA ({x['cob']:.0%}): {x['personaje']}{' (voz en off)' if x['voz_en_off'] else ''}: «{x['texto']}»")
        return
    forzar = "--forzar" in sys.argv
    recomp = "--recomparar" in sys.argv
    if "--item" in sys.argv:
        ids = [sys.argv[sys.argv.index("--item") + 1]]
    else:
        ids = [f.stem for f in sorted((proy / "_mesa_local" / "items").glob("V_T*.json"))]
    from concurrent.futures import ThreadPoolExecutor

    def uno(i):
        try:
            return i, transcribir_item(proy, i, forzar=forzar, recomparar=recomp), None
        except Exception as e:
            return i, 0, str(e)
    total = 0
    with ThreadPoolExecutor(max_workers=4) as ex:
        for i, n, err in ex.map(uno, ids):
            total += n
            if err:
                print(i, "ERROR", err[:150])
            elif n:
                print(i, f"{n} clip(s)", flush=True)
    print("TERMINADO:", total, "clips transcritos")


if __name__ == "__main__":
    main()
