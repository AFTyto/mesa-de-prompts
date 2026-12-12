r"""Mesa de prompts - ESCENAS del proyecto (datos de _mesa_local/escenas.json) y errores heredados del original.

ESCENA = mismo espacio en el mismo lapso de tiempo. Dentro de una escena el escenario es el mismo y el encuadre cambia por toma (lo manda el original); un contraplano que ensena otro lado
del espacio es un LADO de la escena: se aprueba una vez y las demas tomas de ese lado lo reutilizan. El ANCLA de una escena es la imagen aprobada de su escenario.
Los errores de continuidad del original se heredan (copiamos 1:1): cada uno tiene una decision del director (corregir | ignorar | preguntar) en la tarjeta de su toma.
Lo crea arco_gemini.py (una vez por proyecto); esto lo lee y lo mantiene.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\escenas.py --listar                 # una linea por escena (tomas, lugar, ancla, errores pendientes)
    python ...\escenas.py --errores                                                           # errores del original por decidir y los ya decididos
    python ...\escenas.py --ancla E02 ruta/imagen.png [--lado principal]                      # fija la imagen aprobada del escenario (o de un lado) de esa escena
    python ...\escenas.py --decidir T29 corregir|ignorar|preguntar [--nota "..."]              # registra la decision sobre el error del original de esa toma
No genera nada ni gasta."""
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


def num(t):
    m = re.match(r"[TP](\d+)", str(t or ""))
    return int(m.group(1)) if m else None


def ruta(proy):
    return pathlib.Path(proy) / "_mesa_local" / "escenas.json"


def cargar(proy):
    p = ruta(proy)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def escena_de(db, t):
    """Escena de una toma. Las escenas pueden ir intercaladas (se corta del gimnasio al dormitorio y se vuelve), asi que manda la pertenencia explicita (tomas de sus lados, luego insertos) y solo despues el rango desde-hasta."""
    n = num(t)
    if not db or n is None:
        return None
    esc = db.get("escenas", [])
    for e in esc:
        if any(num(x) == n for l in e.get("lados") or [] for x in l.get("tomas") or []):
            return e
    for e in esc:
        if any(num(i.get("toma")) == n for i in e.get("insertos") or []):
            return e
    for e in esc:
        d, h = num(e.get("desde")), num(e.get("hasta")) or num(e.get("desde"))
        if d is not None and d <= n <= h:
            return e
    return None


def lado_de(e, t):
    n = num(t)
    for l in e.get("lados") or []:
        if n in [num(x) for x in l.get("tomas") or [] if num(x) is not None]:
            return l
    return None


def ancla_de(proy, e, lado=None):
    """Imagen aprobada del escenario de la escena: la fijada a mano (por lado o de la escena) o, si no, la del ultimo resultado aprobado de la tarjeta de la fase «escenarios» de esa escena."""
    if lado and lado.get("ancla"):
        return lado["ancla"]
    if e.get("ancla"):
        return e["ancla"]
    for f in sorted((pathlib.Path(proy) / "_mesa_local" / "items").glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        d = d.get("data", d)
        if d.get("fase") == "escenarios" and d.get("escena_id") == e.get("id") and d.get("estado") == "aprobado":
            ok = [r for r in d.get("resultados") or [] if r.get("estado") == "aprobado"]
            if ok:
                return ok[-1]["path"]
    return ""


def registrar(proy, ficha, modelo, huella, fecha):
    """Escribe escenas.json (conservando anclas de escenas que no cambiaron) y siembra escena y error_original en las tarjetas (sin pisar una decision ya tomada)."""
    proy = pathlib.Path(proy)
    previo = cargar(proy)
    viejo = {e["id"]: e for e in (previo or {}).get("escenas", [])}
    escenas = []
    for e in ficha.get("escenas", []):
        e = dict(e)
        v = viejo.get(e.get("id"))
        e["ancla"] = v.get("ancla", "") if v and (v.get("desde"), v.get("hasta")) == (e.get("desde"), e.get("hasta")) else ""
        for er in e.get("errores_original") or []:
            er["recomendada"] = {"rompe": "corregir", "sutil": "ignorar"}.get(er.get("gravedad"), "preguntar")
        escenas.append(e)
    ruta(proy).parent.mkdir(parents=True, exist_ok=True)
    ruta(proy).write_text(json.dumps({"fuente": "gemini", "modelo": modelo, "fecha": fecha, "cortes_huella": huella, "historia": ficha.get("historia", ""),
                                      "personajes": ficha.get("personajes", []), "giros": ficha.get("giros", []), "escenas": escenas}, ensure_ascii=False, indent=1), encoding="utf-8")
    items = proy / "_mesa_local" / "items"
    sembradas = 0
    db = {"escenas": escenas}
    for f in sorted(items.glob("*.json")):
        try:
            card = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        d = card.get("data", card)
        if d.get("fase") not in ("video", "swapA", "limpios", "paqplanos", "frames_finales") or num(d.get("titulo")) is None:
            continue
        e = escena_de(db, d["titulo"])
        if not e:
            continue
        d["escena_id"], d["escena_nombre"] = e.get("id"), e.get("nombre")
        er = [x for x in (e.get("errores_original") or []) if num(x.get("toma")) == num(d["titulo"])] if d.get("fase") == "video" else []
        if er and not (d.get("error_original") or {}).get("decision"):
            d["error_original"] = {"descripcion": er[0].get("descripcion", ""), "gravedad": er[0].get("gravedad", ""), "recomendada": er[0].get("recomendada", ""), "decision": "", "nota": ""}
        f.write_text(json.dumps(card, ensure_ascii=False), encoding="utf-8")
        sembradas += 1
    sembrar_escenarios(proy, escenas)
    return escenas, sembradas


def sembrar_escenarios(proy, escenas):
    """Una tarjeta por escena en la fase «Escenarios» (esc_E##), sin pisar las que ya existen, y la fase en fases.json si falta. Es el ANCLA de la escena: hasta que no se aprueba,
    las tomas de esa escena no estan listas para pedir prompt. Claude escribe luego su prompt desde espacio, luz y objetos fijos de la escena."""
    import time
    proy = pathlib.Path(proy)
    items = proy / "_mesa_local" / "items"
    items.mkdir(parents=True, exist_ok=True)
    nuevas = 0
    import unicodedata

    def pal(t):
        t = unicodedata.normalize("NFD", str(t or "").lower())
        return {w for w in re.findall(r"[a-z]{5,}", "".join(c for c in t if unicodedata.category(c) != "Mn")) if w not in ("escenario", "escena", "casa", "noche", "manana")}
    viejas = []
    for g in sorted(items.glob("*.json")):
        try:
            c = json.loads(g.read_text(encoding="utf-8"))
        except Exception:
            continue
        if c.get("fase") == "escenarios" and not c.get("escena_id"):
            viejas.append((g, c))
    for e in escenas:
        f = items / f"esc_{e.get('id')}.json"
        if f.is_file() or any(c.get("escena_id") == e.get("id") for g, c in [(x, json.loads(x.read_text(encoding="utf-8"))) for x in items.glob("*.json")] if c.get("fase") == "escenarios"):
            continue
        # tarjeta de escenario que ya existia en el proyecto (de antes de las escenas): se enlaza si su nombre coincide con una sola escena
        txt = pal(e.get("nombre", "")) | pal(e.get("espacio", ""))
        cand = [(g, c) for g, c in viejas if pal(c.get("titulo", "")) & txt]
        if len(cand) == 1 and sum(1 for x in escenas if pal(cand[0][1].get("titulo", "")) & (pal(x.get("nombre", "")) | pal(x.get("espacio", "")))) == 1:
            g, c = cand[0]
            c["escena_id"], c["escena_nombre"] = e.get("id"), e.get("nombre")
            g.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
            viejas.remove(cand[0])
            continue
        lados = ", ".join(l.get("nombre", "") for l in e.get("lados") or [])
        card = {"aditivos": [], "consideraciones": "", "depende": None, "estado": "pendiente", "fase": "escenarios", "formato": "9:16 · 2K · escenario sin personajes", "modelo": "Nano Banana 2.1",
                "nota_estado": "", "orden": int(re.sub(r"\D", "", str(e.get("id"))) or 0), "prompt_es": "", "refs": [], "resultados": [], "titulo": f"{e.get('id')} · {e.get('nombre', '')}",
                "subtitulo": f"Escenario de la escena {e.get('id')} ({e.get('desde')}-{e.get('hasta')}); lados: {lados or 'principal'}. Espacio: {e.get('espacio', '')}. Luz: {e.get('luz', '')}. Fijos: {', '.join(e.get('objetos_fijos') or [])}.",
                "escena_id": e.get("id"), "escena_nombre": e.get("nombre"), "upd": int(time.time() * 1000)}
        f.write_text(json.dumps(card, ensure_ascii=False, indent=1), encoding="utf-8")
        nuevas += 1
    cf = proy / "_mesa_local" / "config" / "fases.json"
    if cf.is_file():
        d = json.loads(cf.read_text(encoding="utf-8"))
        if not any(x.get("id") == "escenarios" for x in d.get("lista", [])):
            lista = d.get("lista", [])
            i = next((k + 1 for k, x in enumerate(lista) if x.get("id") == "voces"), next((k + 1 for k, x in enumerate(lista) if x.get("id") == "hojas"), 0))
            lista.insert(i, {"id": "escenarios", "nombre": "4 · Escenarios (uno por escena)"})
            cf.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return nuevas


def tarjetas_con_error(proy):
    out = []
    for f in sorted((pathlib.Path(proy) / "_mesa_local" / "items").glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        d = d.get("data", d)
        if d.get("error_original"):
            out.append((f, d))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proyecto", default=".")
    ap.add_argument("--listar", action="store_true")
    ap.add_argument("--errores", action="store_true")
    ap.add_argument("--ancla", nargs=2, metavar=("ESCENA", "IMAGEN"))
    ap.add_argument("--sembrar", action="store_true", help="crea las tarjetas de escenario (una por escena) que falten")
    ap.add_argument("--lado")
    ap.add_argument("--decidir", nargs=2, metavar=("TOMA", "DECISION"))
    ap.add_argument("--nota", default="")
    a = ap.parse_args()
    proy = pathlib.Path(a.proyecto).resolve()
    db = cargar(proy)
    if not db:
        raise SystemExit("Este proyecto aun no tiene escenas.json: lanza arco_gemini.py (una vez, tras tener los cortes de Premiere).")
    if a.sembrar:
        print(sembrar_escenarios(proy, db["escenas"]), "tarjetas de escenario nuevas")
    elif a.ancla:
        e = next((x for x in db["escenas"] if x["id"] == a.ancla[0]), None)
        if not e:
            raise SystemExit("No existe esa escena")
        if a.lado:
            l = next((x for x in e.get("lados") or [] if x.get("nombre") == a.lado), None)
            if not l:
                raise SystemExit("No existe ese lado en la escena")
            l["ancla"] = a.ancla[1]
        else:
            e["ancla"] = a.ancla[1]
        ruta(proy).write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Ancla de {a.ancla[0]}{' (' + a.lado + ')' if a.lado else ''} = {a.ancla[1]}")
    elif a.decidir:
        t, dec = a.decidir
        if dec not in ("corregir", "ignorar", "preguntar"):
            raise SystemExit("Decision: corregir | ignorar | preguntar")
        hecho = False
        for f, d in tarjetas_con_error(proy):
            if num(d.get("titulo")) == num(t):
                d["error_original"]["decision"] = dec
                d["error_original"]["nota"] = a.nota
                f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
                hecho = True
        print("Decision registrada." if hecho else "Esa toma no tiene error del original marcado.")
    elif a.errores:
        for f, d in tarjetas_con_error(proy):
            er = d["error_original"]
            print(f"{d.get('titulo')} [{er.get('decision') or 'POR DECIDIR'}] ({er.get('gravedad')}; recomendada: {er.get('recomendada')}): {er.get('descripcion')}" + (f" · nota: {er['nota']}" if er.get("nota") else ""))
    else:
        for e in db["escenas"]:
            pend = sum(1 for x in e.get("errores_original") or [] if not any((d.get("error_original") or {}).get("decision") for f, d in tarjetas_con_error(proy) if num(d.get("titulo")) == num(x.get("toma"))))
            print(f"{e['id']} {e.get('desde')}-{e.get('hasta')} · {e.get('nombre')} · lados {len(e.get('lados') or [])} · ancla {'si' if ancla_de(proy, e) else 'NO (falta aprobar el escenario de esta escena)'} · errores del original {len(e.get('errores_original') or [])} ({pend} por decidir)")


if __name__ == "__main__":
    main()
