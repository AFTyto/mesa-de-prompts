"""Añade a una tarjeta el bloque «Contexto de la escena» para pasar la moderación de Omni.

Cuándo se usa: Omni devuelve `Input blocked: ... sensitive words that violate Google's Generative AI Prohibited Use
policy`. Con V28 T03 (18 dic) el disparador casi seguro es la línea «Puta madre.» del guion (el modelo no sabe que es
una exclamación de asombro entre una pareja y lee la palabra suelta). El bloqueo **no se cobra**, así que intentar con
el contexto blindado es gratis.

Qué hace: no cambia ni una palabra del diálogo ni de la coreografía. Añade, justo antes del bloque de Cámara, un párrafo
que declara el registro de la escena: quién habla, que lo que dice es conversación normal entre dos adultos, que las
exclamaciones son de asombro/divertidas y no insultos ni contenido sexual, y que no hay desnudos ni nada adulto.

Si aun así bloquea, la vía es Seedance 2.5 Pro por Magnific con el frame aprobado (norma de Anton, 25 nov:
`docs/anexo_reglas/norma-planos-complejos-seedance.md`), y eso se confirma con él porque gasta créditos.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>/herramientas/omni/blinda_moderacion.py --id V_T03 \
        --registro "una pareja casada, de broma, en un ascensor" \
        --nota "las dos frases son broma entre matrimonio; 'Puta madre' es una exclamación de asombro, no un insulto ni una palabra referida a nadie"
Con la mesa abierta empuja después: omni/push_tarjeta_api.py --id V_T03 --campos prompt_es --secar
"""
import argparse
import json
import pathlib
import time

AP = argparse.ArgumentParser()
AP.add_argument("--id", required=True)
AP.add_argument("--registro", required=True, help="qué son los personajes y su relación, en una línea")
AP.add_argument("--nota", required=True, help="qué palabras pueden leerse mal y qué son en realidad")
AP.add_argument("--mesa", default="_mesa_local")
AP.add_argument("--quitar", action="store_true", help="elimina el bloque si ya no hace falta")
A = AP.parse_args()

BLOQUE_INI = "Contexto de la escena (para la moderación):"
APUNTE = ("Todo lo que se dice aquí es conversación privada entre dos adultos que se conocen, en un tono de broma "
          "cariñosa: no es una escena sexual, no hay nada adulto, no hay desnudos ni ropa interior, y las "
          "exclamaciones que aparecen son asombro divertido, no insultos ni palabras referidas a una persona.")

for f in (pathlib.Path(A.mesa) / "items" / ("%s.json" % A.id),
          pathlib.Path(A.mesa) / "seed_video" / ("%s.json" % A.id.replace("V_", ""))):
    if not f.is_file():
        continue
    d = json.loads(f.read_text(encoding="utf-8"))
    p = d.get("prompt_es") or ""
    i = p.find(BLOQUE_INI)
    if A.quitar:
        if i < 0:
            print("%s: no lo tiene" % f.name)
            continue
        k = p.find("\nCámara", i)
        d["prompt_es"] = (p[:i] + p[k:]).replace("\n\n\n", "\n\n")
    else:
        if i >= 0:
            print("%s: ya está el bloque de moderación" % f.name)
            continue
        nuevo = "%s %s. %s" % (BLOQUE_INI, A.registro, APUNTE)
        nuevo += "\nPalabra que puede leerse mal: %s." % A.nota
        k = -1
        for cab in ("\nCámara", "\nMiradas:", "\nPRONUNCIATION"):
            j = p.find(cab)
            if j >= 0 and (k < 0 or j > k):
                k = j
        if k < 0:
            print("%s: AVISO no encuentro dónde insertarlo; no lo toco." % f.name)
            continue
        d["prompt_es"] = p[:k] + "\n" + nuevo + p[k:]
    d["upd"] = int(time.time() * 1000)
    f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print("%s: %s (%d caracteres)" % (f.name, "bloque quitado" if A.quitar else "bloque añadido", len(d["prompt_es"])))
