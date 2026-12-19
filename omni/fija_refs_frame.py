"""Comprueba y, si falta, coloca el FOTOGRAMA APROBADO como imagen 1 de las tarjetas de toma.

Fija el error que más caro sale al generar: si la tarjeta de vídeo no lleva el fotograma entre sus
referencias, el motor (Omni / Seedance) inventa otro decorado, otra ropa y otro encuadre a partir de
los retratos y del texto, y la toma no se parece a la referencia. `REGLAS_PROMPT_OMNI.md` §2 lo deja
claro: imagen 1 = fotograma inicial exacto; los retratos van después, «solo rasgos, piel y pelo».

Hace dos cosas:
1. Busca el fotograma de cada toma por un orden de patrones (primo la versión con producto, después
   la del cambio de personaje) y, si la tarjeta no lo tiene ya, lo pone como primera referencia.
2. Comprueba que la numeración «imagen 1 / imagen 2 / imagen 3» que escribe el prompt coincide con
   el orden real de las referencias. Si no coincide, lo avisa: el prompt está mandando el retrato al
   sitio del fotograma.

Uso (desde la carpeta del proyecto, p. ej. trabajo/videos/cayenne/V28/):
    python ../../../../herramientas/artefactos/mesa_de_prompts/fija_refs_frame.py --dry
    python ../../../../herramientas/artefactos/mesa_de_prompts/fija_refs_frame.py

Opciones: --tomas T01 T02 (default: todas las tarjetas V_ de la mesa), --prefijo V_ (para mirar el
prompt), --patrones "TOMAS/PRODUCTO/{t}_producto_v{v}.png,TOMAS/SWAP/{t}_swap_v{v}.png", --v 1,
--dry (solo informa). No escribe nada sin encontrar el fichero.
"""
import argparse
import json
import pathlib
import re
import time

REPO = pathlib.Path(__file__).resolve()
ap = argparse.ArgumentParser()
ap.add_argument("--tomas", nargs="*", help="tomas a revisar (default: todas las tarjetas de vídeo)")
ap.add_argument("--items", default="_mesa_local/items")
ap.add_argument("--prefijo", default="V_", help="prefijo de las tarjetas de vídeo (V_ para mirar el prompt)")
ap.add_argument("--patrones", default="TOMAS/PRODUCTO/{t}_producto_v{v}.png,TOMAS/SWAP/{t}_swap_v{v}.png",
                help="patrones de fichero, separados por comas; primero el que más manda")
ap.add_argument("--v", default="1")
ap.add_argument("--dry", action="store_true", help="solo informa, no escribe")
a = ap.parse_args()

ITEMS = pathlib.Path(a.items)
patrones = [p.strip() for p in a.patrones.split(",") if p.strip()]

def nombre(ref):
    """La mesa guarda las refs como {"path","nota"}; los specs las guardan como [ruta, nota] o ruta."""
    if isinstance(ref, str):
        return pathlib.Path(ref).name
    if isinstance(ref, (list, tuple)) and ref:
        return pathlib.Path(str(ref[0])).name
    return pathlib.Path(str(ref.get("path", ""))).name


def busca_frame(card, t):
    """El fotograma de la toma: primero lo que la propia tarjeta declara en `frame_inicial` (lo que
    usa `preparacion.py`), y si no, buscarlo por los patrones."""
    if card.is_file():
        d = json.loads(card.read_text(encoding="utf-8"))
        fi = str(d.get("frame_inicial") or "")
        if fi:
            for base in ("", "_mesa_local/media/"):
                p = pathlib.Path(base) / fi
                if p.is_file():
                    return p
    for pat in patrones:
        for v in ([a.v] if a.v != "auto" else ["1", "2", "3"]):
            p = pathlib.Path(pat.format(t=t, v=v))
            if p.is_file():
                return p
            alt = pathlib.Path("_mesa_local/media") / p
            if alt.is_file():
                return alt
    return None

def tomas_en_la_mesa():
    out = []
    for f in sorted(ITEMS.glob("%sT*.json" % a.prefijo)):
        m = re.search(r"T(\d+)$", f.stem)
        if m:
            out.append("T" + m.group(1))
    return out

tomas = a.tomas or tomas_en_la_mesa()
if not tomas:
    raise SystemExit("no hay tarjetas en %s" % ITEMS)

tocadas = sin_frame = mal_numerado = 0
for t in tomas:
    card = ITEMS / ("%s%s.json" % (a.prefijo, t))
    seed = pathlib.Path("_mesa_local/seed_video") / ("%s.json" % t)
    frame = busca_frame(card, t)
    if not card.is_file():
        print("%s: no existe la tarjeta %s" % (t, card)); sin_frame += 1; continue
    d = json.loads(card.read_text(encoding="utf-8"))
    refs = d.get("refs") or []
    ya = any(nombre(r) == frame.name for r in refs)

    if not frame:
        print("%s: SIN FOTOGRAMA - no lo encuentro por %s" % (t, " | ".join(patrones)))
        sin_frame += 1
    elif ya:
        print("%s: ok, ya tiene el fotograma como referencia" % t)
    else:
        nuevo = [{"path": str(frame), "nota": "Imagen 1: fotograma inicial aprobado (la toma arranca idéntica a esta imagen)."}] + refs
        print("%s: FALTA - coloco %s como imagen 1 (%d refs en total)" % (t, frame, len(nuevo)))
        if not a.dry:
            d["refs"] = nuevo
            d["upd"] = int(time.time() * 1000)
            card.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
            tocadas += 1
        if seed.is_file():
            s = json.loads(seed.read_text(encoding="utf-8"))
            srefs = s.get("refs") or []
            if not any(nombre(r) == frame.name for r in srefs):
                par = [str(frame), "Fotograma inicial aprobado (la toma arranca idéntica a esta imagen)."]
                if not srefs or all(isinstance(r, (list, tuple)) for r in srefs):
                    s["refs"] = [par] + list(srefs)        # el formato del spec: [ruta, nota]
                else:
                    s["refs"] = [{"path": par[0], "nota": par[1]}] + list(srefs)
                if not a.dry:
                    seed.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
                    print("%s: spec %s actualizado" % (t, seed.name))

    # numeración del prompt contra el orden REAL de las referencias (ya con el fotograma colocado)
    pr = d.get("prompt_es") or ""
    citadas = sorted({int(n) for n in re.findall(r"[Ii]magen\s+(\d+)", pr)})
    tras = [str(frame)] + refs if (frame and not ya) else refs
    n_refs = len(tras)
    if citadas and max(citadas) > n_refs:
        print("%s: NUMERACIÓN MAL - el prompt cita hasta la imagen %d y quedarían %d referencias"
              % (t, max(citadas), n_refs))
        mal_numerado += 1
    elif citadas:
        print("%s: numeración ok tras el cambio (el prompt cita 1..%d de %d refs)" % (t, max(citadas), n_refs))

print("\ntarjetas tocadas: %d | sin fotograma: %d | numeración mal: %d%s"
      % (tocadas, sin_frame, mal_numerado, "  (dry: nada escrito)" if a.dry else ""))
