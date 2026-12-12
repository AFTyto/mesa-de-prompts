r"""Mesa de prompts - ARMAR EL PROMPT de una toma de video a partir de un spec minimo y la biblioteca (personajes, lugares, bloques). Claude no lee el prompt expandido.

Que hace: lee _mesa_local/specs/T##.json (solo lo propio de la toma: resumen, objetos, eventos, miradas, camara, emocion, voces, sonido, consistencia, que personajes con que ropa,
que lugar) y lo expande con _mesa_local/biblioteca/personajes.json, lugares.json y herramientas/.../formulas/bloques.json al prompt completo de Omni.
Entrada:  _mesa_local/specs/T##.json  (campos al final)  +  biblioteca del proyecto  +  formulas/bloques.json (global, viaja con la mesa).
Salida:   por defecto IMPRIME solo un resumen (tokens aprox., refs, avisos). --ver imprime el prompt; --escribir lo guarda en la tarjeta V_T##.json (prompt_final).
Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\armar_prompt.py T01 [T02 ...|--todo] [--comparar] [--ver] [--escribir] [--forzar]
  --comparar  compara con el prompt_final/prompt_es que ya tiene la tarjeta (palabras en comun, sin tocar nada).
  --escribir  guarda en la tarjeta prompt_final y prompt_armado_sha; si el director edito el prompt a mano desde el ultimo armado, NO lo pisa (usa --forzar).
Cuando NO usarlo: el acting, el dialogo y las miradas de cada toma se escriben a mano en el spec; esto solo expande lo estable. No genera nada de pago.
Formulas de acciones: en el spec, "formulas": [{"id", "params"}]; `--formulas` lista las que hay (formulas/acciones.json).
Campos del spec: duracion, resumen (o intro_texto verbatim), personajes [{id, ropa}], lugar {id, anclajes} o lugar_texto, objetos, eventos, miradas, camara, emocion,
  voces {nadie:"..."} o {dialogo:[{quien, tono, frase, matiz}]} o voces_texto (verbatim), sonido, consistencia, imagen_limpia (true/false).
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import hashlib
import json
import pathlib
import re
import sys

AQUI = pathlib.Path(__file__).resolve().parent
FORMULAS = AQUI / "formulas" / "bloques.json"
ACCIONES = AQUI / "formulas" / "acciones.json"
ETIQ = {"objetos": "Objetos", "eventos": "Guion de eventos", "miradas": "Miradas", "camara": "Cámara", "emocion": "Emoción", "sonido": "Sonido", "consistencia": "Consistencia"}


def cargar(proy):
    bib = proy / "_mesa_local" / "biblioteca"
    return (json.loads(FORMULAS.read_text(encoding="utf-8")),
            json.loads((bib / "personajes.json").read_text(encoding="utf-8")),
            json.loads((bib / "lugares.json").read_text(encoding="utf-8")))


def armar(spec, F, PER, LUG, avisos):
    B = {k: v["texto"] for k, v in F["bloques"].items()}
    num = F["numeros"]
    pers = [(PER[p["id"]], p.get("ropa", "")) for p in spec["personajes"]]
    sec = {}
    sec["intro"] = spec["intro_texto"].strip() if spec.get("intro_texto") else B["intro"].format(duracion=spec["duracion"], resumen=spec["resumen"].strip())
    # Referencias: imagen 1 = fotograma inicial; luego rostro y hoja de cada personaje (en el orden del spec)
    refs, partes, n = [f"TOMAS/APROBADAS/{spec['toma']}.png"], [B["ref_inicial"]], 1
    for p, _ in pers:
        n += 1
        partes.append(B["ref_rostro"].format(n=n, nombre=p["nombre"]))
        refs.append(p["refs"]["rostro"])
        n += 1
        partes.append(B["ref_hoja"].format(n=n, nombre=p["nombre"]))
        refs.append(p["refs"]["hoja"])
    lista = " y ".join(f"{p['articulo']} {p['nombre']}" for p, _ in pers)
    partes.append(B["ref_unicos"].format(lista=lista) + (" " + spec["ref_extra"].strip() if spec.get("ref_extra") else ""))
    sec["referencias"] = "Referencias. " + " ".join(partes)
    # Personajes
    for p, ropa in pers:
        if not ropa:
            avisos.append(f"falta la ropa de {p['nombre']} en el spec")
    sec["personajes"] = "Personajes. " + " ".join(f"{p['nombre']}: {p['desc']}; lleva {ropa}." for p, ropa in pers) + " " + (B["conserva_uno"] if len(pers) == 1 else B["conserva_varios"])
    # Lugar
    if spec.get("lugar_texto"):
        sec["lugar"] = "Lugar y anclajes. " + spec["lugar_texto"].strip()
    else:
        lg = spec["lugar"]
        if lg["id"] not in LUG:
            raise SystemExit(f"lugar desconocido: {lg['id']} (lugares: {', '.join(LUG)})")
        sec["lugar"] = "Lugar y anclajes. " + LUG[lg["id"]]["base"].strip() + (" " + lg["anclajes"].strip() if lg.get("anclajes") else "")
    for k in ("objetos", "eventos", "miradas", "camara", "emocion"):
        sec[k] = f"{ETIQ[k]}. {spec[k].strip()}"
    # Voces
    v = spec.get("voces")
    if spec.get("voces_texto"):
        sec["voces"] = "Voces. " + spec["voces_texto"].strip()
    elif v and v.get("nadie") is not None:
        sec["voces"] = "Voces. " + B["voces_nadie"].format(detalle=v["nadie"].strip())
    elif v and v.get("dialogo"):
        d = v["dialogo"]
        t = ["Voces.", B["voces_dialogo_intro"].format(cuantos=num[str(len(d))]) if len(d) > 1 else f"Solo habla {PER[d[0]['quien']]['nombre']} y dice su frase una sola vez."]
        for x in d:
            p = PER[x["quien"]]
            t.append(B["voz_personaje"].format(nombre=p["nombre"], voz=p["voz"], tono=x.get("tono", ""), acento=p["acento"], frase=x["frase"], matiz=x["matiz"].strip()))
        t.append(B["voces_cierre_dialogo"])
        sec["voces"] = " ".join(t)
    else:
        raise SystemExit("el spec necesita voces (nadie | dialogo | voces_texto)")
    sec["sonido"] = f"Sonido. {spec['sonido'].strip()} {B['sin_musica_ni_texto']}"
    sec["consistencia"] = f"Consistencia. {spec['consistencia'].strip()}" + (" " + B["imagen_limpia"] if spec.get("imagen_limpia", True) else "")
    # Recetas de acciones (formulas/acciones.json): cada una anade su texto a su seccion; los parametros salen del spec
    if spec.get("formulas"):
        AC = json.loads(ACCIONES.read_text(encoding="utf-8"))["formulas"]
        for f in spec["formulas"]:
            r = AC.get(f["id"])
            if not r:
                raise SystemExit(f"formula desconocida: {f['id']} (ver: armar_prompt.py --formulas)")
            falta = [k for k in r.get("parametros", []) if k not in f.get("params", {})]
            if falta:
                raise SystemExit(f"la formula {f['id']} necesita los parametros: {', '.join(falta)}")
            if r["estado"] != "validada":
                avisos.append(f"la formula {f['id']} esta '{r['estado']}': aun no confirmada con un clip real")
            if r.get("fuera_del_prompt"):
                avisos.append(f"{f['id']} (fuera del prompt): {r['fuera_del_prompt']}")
            for sk, tx in r["secciones"].items():
                sec[sk] = sec[sk].rstrip() + " " + tx.format(**f.get("params", {}))
    texto = "\n\n".join(sec[k] for k in F["orden"])
    return texto, refs


def toks(t):
    return round(len(t) / 3.6)


def palabras(t):
    return re.findall(r"\w+", t.lower())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tomas", nargs="*")
    ap.add_argument("--todo", action="store_true")
    ap.add_argument("--comparar", action="store_true")
    ap.add_argument("--ver", action="store_true")
    ap.add_argument("--escribir", action="store_true")
    ap.add_argument("--forzar", action="store_true")
    ap.add_argument("--formulas", action="store_true", help="lista las formulas de acciones (id, estado, cuando) y sale")
    a = ap.parse_args()
    if a.formulas:
        for k, r in json.loads(ACCIONES.read_text(encoding="utf-8"))["formulas"].items():
            print(f"{k} [{r['estado']}] {r['nombre']} | params: {', '.join(r.get('parametros', [])) or '-'} | {r['cuando']}")
        return
    proy = pathlib.Path(".").resolve()
    sp = proy / "_mesa_local" / "specs"
    if not sp.exists():
        sys.exit(f"{proy} no tiene _mesa_local/specs (¿estas en la carpeta del proyecto?)")
    tomas = sorted(p.stem for p in sp.glob("T*.json") if re.fullmatch(r"T\d+", p.stem)) if a.todo else a.tomas
    if not tomas:
        sys.exit("indica T## o --todo")
    F, PER, LUG = cargar(proy)
    for t in tomas:
        spec = json.loads((sp / f"{t}.json").read_text(encoding="utf-8"))
        spec["toma"] = t
        avisos = []
        texto, refs = armar(spec, F, PER, LUG, avisos)
        for r in refs:
            if not (proy / r).exists():
                avisos.append(f"no existe la imagen de referencia {r}")
        lin = f"{t}: prompt ~{toks(texto)} tok ({len(texto)} car.) | spec {toks(json.dumps(spec, ensure_ascii=False))} tok | {len(refs)} refs"
        card = proy / "_mesa_local" / "items" / f"V_{t}.json"
        it = json.loads(card.read_text(encoding="utf-8")) if card.exists() else None
        if a.comparar and it:
            viejo = (it.get("prompt_final") or it.get("prompt_es") or "")
            pv, pn = palabras(viejo), palabras(texto)
            comun = sum((__import__("collections").Counter(pv) & __import__("collections").Counter(pn)).values())
            lin += f" | vs tarjeta: {comun}/{len(pv)} palabras del viejo estan en el nuevo, {comun}/{len(pn)} del nuevo estan en el viejo"
        print(lin)
        for x in avisos:
            print("   AVISO:", x)
        if a.ver:
            print(texto + "\n")
        if a.escribir:
            if not it:
                print("   no hay tarjeta V_%s.json: nada que escribir" % t)
                continue
            sha = hashlib.sha1(texto.encode("utf-8")).hexdigest()[:12]
            actual = (it.get("prompt_final") or "").strip()
            previo = it.get("prompt_armado_sha")
            if actual and not a.forzar and (previo is None or hashlib.sha1(actual.encode("utf-8")).hexdigest()[:12] != previo):
                print("   NO escrito: la tarjeta ya tiene un prompt_final que no es el ultimo armado (¿editado por el director?). Usa --forzar para sustituirlo.")
                continue
            it["prompt_final"], it["prompt_armado_sha"] = texto, sha
            it["pedir_prompt"] = 0
            card.write_text(json.dumps(it, ensure_ascii=False, indent=2), encoding="utf-8")
            print("   escrito en la tarjeta (prompt_final)")


if __name__ == "__main__":
    main()
