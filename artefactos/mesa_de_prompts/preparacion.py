r"""Mesa de prompts - COMPUERTA «lista para prompt» y toma PILOTO por escena (la misma regla que aplica la web, para que Claude la vea por terminal).

Una toma de video no pide su prompt hasta tener: frame inicial aprobado (y su swap/limpio/paquete aprobados), escenario de su escena aprobado, intencion aprobada,
destino elegido por el director y el error del original decidido. Cada escena se genera empezando por su toma PILOTO (la primera): hasta que su clip no esta aprobado,
las demas de la escena no piden generacion. «Saltar la compuerta» (campo compuerta_saltada) es una excepcion visible, toma a toma.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\preparacion.py            # resumen: cuantas tomas listas, cuales y que les falta (una linea por escena)
    python ...\preparacion.py T21                                                    # que le falta a esa toma, y quien es el piloto de su escena
No genera nada ni gasta. Lo importa cambios_mesa.py (avisa si piden prompt de una toma sin preparar)."""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import json
import pathlib
import re
import sys


def cargar(proy):
    out = []
    for f in sorted((pathlib.Path(proy) / "_mesa_local" / "items").glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        d = d.get("data", d)
        d["_id"] = f.stem
        out.append(d)
    return out


def num(it):
    m = re.fullmatch(r"T(\d+)", str(it.get("titulo") or ""))
    return int(m.group(1)) if m else None


def clip_ok(it):
    return any(r.get("estado") == "aprobado" for r in it.get("resultados") or [])


def falta(it, cards):
    """Lista de lo que falta antes de pedir el prompt de esta toma ([] = lista; None = no aplica)."""
    n = num(it)
    if it.get("fase") != "video" or n is None:
        return None
    f = []
    pend = [x for x in cards if x.get("fase") in ("swapA", "limpios", "paqplanos") and re.sub(r"\D", "", str(x.get("titulo") or "")) == str(n) and x.get("estado") != "aprobado"]
    if not it.get("frame_inicial") or pend:
        f.append("frame inicial aprobado" + (" (falta: " + ", ".join({"swapA": "swap", "limpios": "limpio", "paqplanos": "paquete"}[x["fase"]] for x in pend) + ")" if pend else ""))
    esc = [x for x in cards if x.get("fase") == "escenarios" and x.get("escena_id") == it.get("escena_id")]
    if it.get("escena_id") and esc and not any(x.get("estado") == "aprobado" and any(r.get("estado") == "aprobado" for r in x.get("resultados") or []) for x in esc):
        f.append(f"escenario de {it['escena_id']} aprobado")
    if not (it.get("intenciones") and it.get("intencion_estado") in ("aprobada", "corregida")):
        f.append("intencion aprobada" if it.get("intenciones") else "intencion por escribir (la escribe Claude)")
    if not it.get("destino_elegido"):
        f.append("destino elegido por el director")
    if it.get("error_original") and not it["error_original"].get("decision"):
        f.append("error del original por decidir")
    return f


def piloto(it, cards):
    if it.get("fase") != "video" or not it.get("escena_id") or num(it) is None:
        return None
    L = sorted((x for x in cards if x.get("fase") == "video" and x.get("escena_id") == it["escena_id"] and num(x) is not None), key=num)
    return L[0] if len(L) > 1 else None


def bloqueo_piloto(it, cards):
    p = piloto(it, cards)
    return bool(p) and p is not it and not clip_ok(p) and not clip_ok(it) and not it.get("compuerta_saltada")


def aviso_prompt(it, cards):
    """Texto de aviso para cambios_mesa cuando piden el prompt de una toma sin preparar ('' si todo bien o no aplica)."""
    f = falta(it, cards)
    if not f or it.get("compuerta_saltada") or clip_ok(it):
        return ""
    return "OJO, toma sin preparar (la web no deberia dejar pedirlo): falta " + "; ".join(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("toma", nargs="?")
    ap.add_argument("--proyecto", default=".")
    a = ap.parse_args()
    cards = cargar(a.proyecto)
    if a.toma:
        n = num({"titulo": a.toma.upper()})
        it = next((x for x in cards if x.get("fase") == "video" and num(x) == n), None)
        if not it:
            raise SystemExit("No hay tarjeta de video de esa toma")
        f = falta(it, cards)
        p = piloto(it, cards)
        print(f"{it['titulo']}: " + ("LISTA para pedir el prompt" if not f else "falta " + "; ".join(f)))
        if p:
            print(f"Piloto de {it['escena_id']}: {p['titulo']} ({'clip aprobado' if clip_ok(p) else 'sin clip aprobado'})" + (" -> esta toma espera al piloto" if bloqueo_piloto(it, cards) else ""))
        return
    por = {}
    for it in cards:
        f = falta(it, cards)
        if f is None or clip_ok(it) or (it.get("prompt_final") or "").strip():
            continue
        por.setdefault(it.get("escena_id") or "sin escena", []).append((num(it), f))
    if not por:
        print("Ninguna toma pendiente de preparar (todas con clip o con prompt).")
    for esc in sorted(por):
        L = sorted(por[esc])
        listas = [n for n, f in L if not f]
        c = {}
        for n, f in L:
            for x in f:
                c[x.split(" (")[0]] = c.get(x.split(" (")[0], 0) + 1
        print(f"{esc}: {len(listas)}/{len(L)} listas" + (" · listas: " + ",".join(f"T{n}" for n in listas) if listas else "") + (" · falta -> " + "; ".join(f"{k} x{v}" for k, v in sorted(c.items(), key=lambda kv: -kv[1])) if c else ""))


if __name__ == "__main__":
    main()
