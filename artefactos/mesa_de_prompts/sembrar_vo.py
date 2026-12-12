r"""Mesa de prompts - siembra la fase «9 · VO»: una tarjeta por cada frase de voz en off, generada con el PERSONAJE HABLANDO A CAMARA.
Regla de Anton (30 nov 2026): la VO no se genera «en off» (cambia el timbre); se genera con el personaje a camara, se aprueba en la pestaña VO y,
al aprobarla, aprobados.py la deja en APROBADOS_1080/<Vxx>_T##_VO.mp4: esa VO va DETRAS de la toma T##; en edicion se usa solo su audio.

Uso (desde trabajo/videos/<Vxx>/, con la mesa abierta o cerrada):
  python <repo>\herramientas\artefactos\mesa_de_prompts\sembrar_vo.py --plan _mesa_local\config\vo_plan.json [--plantilla V_T26] [--rehacer]

Comprobar que ninguna frase «(voz en off)» del guion se queda sin tarjeta:  python sembrar_vo.py --verificar  (tambien se hace al sembrar)

vo_plan.json:  {"lista": [{"toma": 27, "personaje": "COACH RICARDO", "frase": "texto exacto en español", "detras_de": [27]}, ...]}
  toma      = numero de toma con el que se nombra el clip (V565_T27_VO.mp4).
  detras_de = tomas sobre las que suena (informativo, se muestra en la tarjeta).
La tarjeta se clona de la plantilla (una toma ya aprobada donde ese personaje habla a camara en el mismo encuadre: fotograma inicial, refs, voz).
Las tarjetas nacen en estado «pendiente»: Anton aprueba el prompt y dice «lanza» (generar_tomas.py --ids V_T27_VO,...). No genera nada ni gasta.
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import json
import math
import pathlib
import re

ap = argparse.ArgumentParser()
ap.add_argument("--proyecto", default=".")
ap.add_argument("--plan", default=None, help="vo_plan.json; sin el, solo se verifica el guion contra las tarjetas (--verificar)")
ap.add_argument("--verificar", action="store_true", help="comprueba que CADA frase marcada «(voz en off)» del guion esta en alguna tarjeta; no siembra nada")
ap.add_argument("--guion", default="guion_texto.txt", help="guion del proyecto con lineas «PERSONAJE (voz en off): frase»")
ap.add_argument("--plantilla", default="V_T26")
ap.add_argument("--rehacer", action="store_true", help="reescribe tarjetas VO que ya existen (pierde sus resultados)")
a = ap.parse_args()
PROY = pathlib.Path(a.proyecto).resolve()
DATOS = PROY / "_mesa_local"
ITEMS = DATOS / "items"


def leer(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def escribir(p, obj):
    pathlib.Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def secciones(prompt):
    """Parte el prompt en sus secciones por el rotulo («Referencias.», «Personajes.», ...)."""
    claves = ["Referencias.", "Personajes.", "Lugar y anclajes.", "Objetos.", "Guion de eventos.", "Cámara.", "Emoción.", "Voces.", "Sonido.", "Consistencia."]
    pos = [(prompt.find("\n\n" + c), c) for c in claves]
    pos = [(p, c) for p, c in pos if p >= 0]
    pos.sort()
    out = {"intro": prompt[:pos[0][0]] if pos else prompt}
    for i, (p, c) in enumerate(pos):
        fin = pos[i + 1][0] if i + 1 < len(pos) else len(prompt)
        out[c] = prompt[p + 2:fin].strip()
    return out


def _norm(s):
    import unicodedata
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ ]", " ", s).split()


def verificar():
    """Cada frase del guion etiquetada «(voz en off)» tiene que estar en el dialogo de alguna tarjeta (VO o toma). Avisa de las que no
    (V565: «Así llegan enteras hasta el fondo…» se quedó sin VO por no comprobarlo). Devuelve la lista de frases sin tarjeta."""
    import difflib
    g = pathlib.Path(a.guion)
    if not g.is_absolute():
        g = PROY / g
    if not g.exists():
        print(f"No encuentro el guion {g}: pasa --guion <ruta> para verificar las voces en off.")
        return []
    frases = []
    for l in g.read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r"^(.+?) \(voz en off\): (.*)$", l.strip())
        if m:
            frases.append((m.group(1), m.group(2)))
    tarjetas = []
    for f in sorted(ITEMS.glob("*.json")):
        try:
            d = leer(f)
        except Exception:
            continue
        txt = " ".join(str(x).split(":", 1)[-1] for x in (d.get("dialogo") or []))
        tarjetas.append((f.stem, _norm(txt)))
    sin = []
    for pers, fr in frases:
        w = _norm(fr)
        if not w:
            continue
        mejor, donde = 0.0, ""
        for iid, tw in tarjetas:
            if not tw:
                continue
            sm = difflib.SequenceMatcher(None, w, tw, autojunk=False)
            cubierto = sum(b.size for b in sm.get_matching_blocks()) / len(w)
            if cubierto > mejor:
                mejor, donde = cubierto, iid
        if mejor < 0.85:
            sin.append((pers, fr, mejor, donde))
    print(f"Voces en off del guion: {len(frases)} · sin tarjeta: {len(sin)}")
    for pers, fr, c, donde in sin:
        print(f"  SIN VO: {pers}: «{fr}»" + (f"  (lo mas parecido: {donde}, {c:.0%})" if donde else ""))
    if not sin and frases:
        print("  Todas las frases en off tienen su tarjeta.")
    return sin


def main():
    if a.verificar or not a.plan:
        verificar()
        return
    plan = leer(a.plan)["lista"]
    t = leer(ITEMS / f"{a.plantilla}.json")
    sec = secciones(t["prompt_es"])
    nuevos = []
    for e in plan:
        n = int(e["toma"])
        iid = f"V_T{n:02d}_VO"
        p = ITEMS / f"{iid}.json"
        if p.exists() and not a.rehacer:
            print(iid, "ya existe, se deja (usa --rehacer para reescribir)")
            continue
        frase, pers = e["frase"].strip(), e.get("personaje", "COACH RICARDO")
        palabras = len(re.findall(r"\w+", frase))
        habla = palabras / 2.0   # ~2 palabras/s a ritmo medio-lento (medido en T26: 7 palabras = 3,9 s)
        dur = int(max(4, min(15, math.ceil(habla + 1.5))))
        fin = dur - 1.2
        origen = leer(ITEMS / f"V_T{n:02d}.json") if (ITEMS / f"V_T{n:02d}.json").exists() else {}
        detras = e.get("detras_de") or [n]
        intro = ("Una sola toma continua, sin cortes. Sentado en una banca de un gimnasio, inclinado hacia adelante con las manos entrelazadas entre las rodillas, "
                 f"el coach Ricardo explica con calma, mirando directo al lente: \"{frase}\" La toma termina con el coach en la misma posición, con las manos "
                 "entrelazadas, mirando al lente con firmeza tranquila y con la boca cerrada.")
        eventos = ("Guion de eventos.\n"
                   f"0-{fin:.1f} segundos: Desde el primer instante el coach mira directo al lente, con las manos entrelazadas, y ya está hablando. Evento principal: dice, "
                   "en español de México, con voz serena, segura y didáctica, a ritmo medio-lento, como quien explica algo importante sin dramatizarlo: "
                   f"\"{frase}\" Mientras habla solo mueve un poco la cabeza y las cejas para dar énfasis; las manos se quedan entrelazadas. La frase termina COMPLETA, "
                   f"cada sílaba incluida la última palabra, antes de los {fin:.1f} segundos.\n"
                   f"{fin:.1f}-{dur} segundos: Nadie habla. El coach respira y mira directo al lente con firmeza tranquila, con la boca cerrada, sin abrirla. "
                   "Al final está en la misma posición, con las manos entrelazadas, mirando al lente con la boca cerrada; nada más cambia.")
        emocion = ("Emoción.\nEl coach está sereno y seguro de principio a fin, con la misma emoción constante, sin escalada: explica algo importante como quien lo ha dicho muchas veces. "
                   "Las cejas están relajadas, la mandíbula tranquila y los ojos firmes y amables.")
        orden = ["Referencias.", "Personajes.", "Lugar y anclajes.", "Objetos."]
        partes = [intro] + [sec[c] for c in orden if c in sec] + [eventos, sec.get("Cámara.", ""), emocion] + [sec[c] for c in ("Voces.", "Sonido.", "Consistencia.") if c in sec]
        prompt = "\n\n".join(x for x in partes if x)
        d = {
            "fase": "vo", "orden": n * 10 + (1 if iid.endswith("2_VO") else 0), "titulo": f"T{n:02d} VO",
            "subtitulo": f"VO de {pers.title()} a cámara · va DETRÁS de " + ", ".join(f"T{x:02d}" for x in detras) +
                         (f" · {origen.get('subtitulo', '').split(' · ')[0]}" if origen else ""),
            "rango": origen.get("rango", ""), "modelo": t.get("modelo", "Omni 1.2 Flash"), "formato": t.get("formato", "9:16 · audio nativo"),
            "complejidad": "simple", "clip_original": origen.get("clip_original", t.get("clip_original", "")), "tira": origen.get("tira", ""),
            "frame_inicial": t.get("frame_inicial", ""), "final_orig": "", "original_texto": origen.get("original_texto", ""),
            "dialogo": [f"{pers}: {frase}"], "duracion": dur, "ruta": "api360",
            "ruta_motivo": "API 360p. VO del personaje a cámara (regla de Anton 30 nov): se usa solo el audio en edición; el vídeo no se ve.",
            "modo_frames": "inicial", "correcciones": "",
            "riesgos": (f"VO a cámara para conservar el timbre. {palabras} palabras ≈ {habla:.1f} s a ritmo medio-lento; clip de {dur} s con la frase terminada antes de {fin:.1f} s. "
                        "Vigilar: que Omni no corte la última palabra, que no añada texto y que el timbre sea el de las demás tomas del coach. La imagen no importa (solo se usa el audio)."),
            "consideraciones": "", "aditivos": [], "refs": t.get("refs", []), "estado": "pendiente", "nota_estado": "",
            "prompt_es": prompt, "vo_detras_de": detras, "resultados": [],
            "interpretacion": {
                "quien": f"Habla solo {pers.title()}: «{frase}» (voz en off del guion, generada a cámara para conservar el timbre).",
                "emocion": "Serenidad segura y didáctica, constante, sin escalada.",
                "miradas": "Mira directo al lente (regla de VO a cámara: excepción a «nunca a cámara»).",
                "manos": "Entrelazadas entre las rodillas; no hacen nada.",
                "camara": "Plano medio frontal, fijo, el mismo del fotograma inicial.",
                "inicio": "Idéntico al fotograma inicial de la plantilla.",
                "fin": "Misma posición, boca cerrada, mirada al lente.",
            },
        }
        escribir(p, d)
        nuevos.append((iid, dur, palabras))
        print(f"{iid}: {palabras} palabras, {dur} s -> {frase[:60]}")
    # pestaña VO en la configuracion de fases (antes de «Pruebas»)
    pf = DATOS / "config" / "fases.json"
    fases = leer(pf)
    if not any(f["id"] == "vo" for f in fases["lista"]):
        i = next((k for k, f in enumerate(fases["lista"]) if f["id"] == "pruebas"), len(fases["lista"]))
        fases["lista"].insert(i, {"id": "vo", "nombre": "9 · VO (el personaje a cámara)"})
        escribir(pf, fases)
        print("Pestaña VO añadida a fases.json")
    print(f"Sembradas {len(nuevos)} tarjetas VO (pendientes de tu aprobación).")
    verificar()   # al terminar, avisa de las frases «(voz en off)» del guion que siguen sin tarjeta


if __name__ == "__main__":
    main()
