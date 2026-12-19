"""Convierte el bloque «Eventos, con estos tiempos:» de una tarjeta en `Coreografía:` (sin tiempos).

De dónde sale: V28 T01 (18 dic). Anton: «no pongas segundos a cada acción porque eso también provoca confusión».
El texto del prompt se conserva (son frases ya aprobadas); lo que se cambia es la FORMA: cada acción pasa a su propia
línea, en orden, encadenada con las demás, y los `0,0-1,5 s` desaparecen. El bloque de miradas y el de cámara no se tocan.

Además, si la toma tiene dos personas y un objeto que pasa de una a otra, añade el reparto de manos por su TRABAJO
(LA MANO DE LA CÁPSULA / LA MANO DE LA TAZA) y el bloque «Lo que NO pasa en esta toma». Es lo que cerró el acting de T01:
«su mano izquierda» / «esa misma mano» no ancla nada; «LA MANO DE LA CÁPSULA» sí.

`--plan` no escribe nada: imprime, por toma, cuántas acciones tiene y los segundos que harían falta para caber
(1,5 s por acción: lo que midió T01, que con 4,8 s y 6 acciones siempre sacrificaba una, y con 8 s las sacó todas).

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>/herramientas/omni/coreo_tomas.py --plan
    python <repo>/herramientas/omni/coreo_tomas.py --ids V_T02 V_T03
    python <repo>/herramientas/omni/coreo_tomas.py --todos
Con la mesa abierta hay que empujar después: omni/push_tarjeta_api.py --id V_T02 --campos prompt_es --secar
Las tarjetas que ya están convertidas se detectan y se dejan intactas.
"""
import argparse
import json
import pathlib
import re
import time

AP = argparse.ArgumentParser()
AP.add_argument("--ids", nargs="*", help="tarjetas a convertir (p. ej. V_T02 V_T03)")
AP.add_argument("--todos", action="store_true", help="todas las tarjetas V_T##")
AP.add_argument("--mesa", default="_mesa_local")
AP.add_argument("--plan", action="store_true", help="solo informa: acciones y segundos necesarios")
A = AP.parse_args()

MESA = pathlib.Path(A.mesa)
ITEMS = MESA / "items"
SPECS = MESA / "seed_video"

RE_T = re.compile(r"(\d,\d+)-(\d,\d+)\s*s")
MIN_POR_ACCION = 1.5


def tarjetas():
    out = []
    for f in sorted(ITEMS.glob("V_T*.json")):
        if not A.todos and (f.stem not in (A.ids or [])):
            continue
        out.append(f)
    if not out:
        raise SystemExit("no hay tarjetas que convertir (usa --ids o --todos)")
    return out


def partes(bloque):
    """Devuelve las acciones en orden, una por línea, sin los marcas de tiempo."""
    trozos = RE_T.split(bloque)
    # trozos: [prefijo, ini, fin, accion, ini, fin, accion, ...]
    acts = []
    for k in range(3, len(trozos), 3):
        acc = trozos[k].strip()
        acc = re.sub(r"\s+", " ", acc).strip(" .;")
        if acc:
            acts.append(acc)
    return acts


def manos(tom):
    txt = (tom.get("prompt_es") or "").lower()
    if not any(w in txt for w in ("cápsula", "softgel", "cápsulas")):
        return False
    if not any(w in txt for w in ("él", "marido", "hombre", "novio", "compañero")):
        return False
    return any(w in txt for w in ("le da", "le entrega", "se la da", "traspaso", "recibe", "pasa de"))


def convertir(f):
    card = json.loads(f.read_text(encoding="utf-8"))
    p = card.get("prompt_es") or ""
    if "Coreografía" in p:
        return f, "ya está convertida", 0
    i = p.find("Eventos")
    if i < 0:
        return f, "no tiene bloque Eventos: no la toco", 0
    k = -1
    for cab in ("\nMiradas:", "\nCámara", "\nObjetos:", "\nActuación"):
        j = p.find(cab, i + 8)
        if j >= 0 and (k < 0 or j < k):
            k = j
    if k < 0:
        return f, "no encuentro el fin del bloque Eventos: no la toco", 0
    acts = partes(p[i:k])
    if not acts:
        return f, "el bloque Eventos no tiene acciones con tiempos: no la toco", 0
    coreo = "Coreografía, en este orden, hecha de una sola vez y en paralelo, sin prisa:\n" + \
            "\n".join("- " + a + "." for a in acts)
    extra = ""
    if manos(card):
        extra = ("\n\nReparto de manos (cada mano tiene un trabajo y lo mantiene toda la toma): la mano que recibe el "
                 "objeto es LA MANO DEL OBJETO, y esa misma mano es la única que lo sube a su boca; la mano que coge "
                 "la taza o el envase es LA MANO DEL ENVASE. Los brazos nunca se cruzan por delante del cuerpo y el "
                 "objeto no cambia de mano.\n"
                 "Lo que NO pasa en esta toma, en ningún fotograma: la persona que habla no acerca su mano a la boca "
                 "de la otra; el objeto no desaparece, no se duplica y no flota; nadie se queda con las manos vacías "
                 "después de recibirlo.")
    nuevo = p[:i] + coreo + extra + p[k:]
    card["prompt_es"] = nuevo
    card["prompt_nucleo"] = "coreografía sin tiempos (patrón V28 T01, Anton 18 dic)"
    card["upd"] = int(time.time() * 1000)
    f.write_text(json.dumps(card, ensure_ascii=False, indent=2), encoding="utf-8")
    sp = SPECS / ("%s.json" % f.stem.replace("V_", ""))
    if sp.is_file():
        d = json.loads(sp.read_text(encoding="utf-8"))
        d["prompt_es"] = nuevo
        d["upd"] = int(time.time() * 1000)
        sp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        print("  spec %s actualizada" % sp.name)
    return f, "convertida: %d acciones, sin tiempos" % len(acts), len(acts)


if A.plan:
    tot = 0
    for f in tarjetas():
        card = json.loads(f.read_text(encoding="utf-8"))
        p = card.get("prompt_es") or ""
        i = p.find("Eventos")
        n = len(partes(p[i:p.find("\nMiradas:", i)])) if i >= 0 else len(re.findall(r"^- ", p, re.M))
        corte = float(card.get("corte_real_s") or card.get("duracion") or 0)
        if not corte:
            mp = pathlib.Path("mapa_guion_cortes.json")
            if mp.is_file():
                for c in (json.loads(mp.read_text(encoding="utf-8")) or []):
                    if str(c.get("corte")) == f.stem.replace("V_", ""):
                        corte = float(c.get("dur") or c.get("fin", 0) - c.get("ini", 0))
        falta = round(max(corte, n * MIN_POR_ACCION), 2)
        tot += 1
        print("%s: %d acciones | corte %s s | para caber hacen falta %s s%s"
              % (f.stem, n, corte, falta, "  <- darle aire (se recorta en montaje)" if falta > corte else ""))
    print("tarjetas: %d" % tot)
else:
    for f in tarjetas():
        f, msg, n = convertir(f)
        print("%s: %s" % (f.stem, msg))
