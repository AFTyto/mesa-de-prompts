r"""Mesa de prompts - QUE HA CAMBIADO EL DIRECTOR desde la ultima vez que Claude miro. Es lo primero que Claude ejecuta al empezar o retomar un turno con la mesa abierta.

El director edita y aprueba en el navegador; Claude no se entera solo. Este script compara cada tarjeta de <proyecto>/_mesa_local/items/ con la foto guardada la ultima vez
(<proyecto>/_mesa_local/.visto.json) y cuenta: tarjetas nuevas, estado (pendiente/aprobado/corregir), nota de estado, prompt editado (con +palabras y -palabras),
consideraciones, aditivos, y por cada resultado su estado y su nota (ahi van las correcciones de acting, mirada, etc.).

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\cambios_mesa.py            # muestra lo nuevo
    python <repo>\herramientas\artefactos\mesa_de_prompts\cambios_mesa.py --marcar   # lo muestra y lo da por leido (siguiente vez solo saldra lo posterior)
    python ... --todo                                                                  # ignora la foto: resumen de todas las tarjetas con algo pendiente
Primera vez (sin foto): todo cuenta como nuevo; Claude debe usar --marcar tras leerlo.
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import difflib
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lecciones as LEC
import preparacion as PREP

ap = argparse.ArgumentParser()
ap.add_argument("--proyecto", default=".")
ap.add_argument("--marcar", action="store_true")
ap.add_argument("--todo", action="store_true")
a = ap.parse_args()
proy = pathlib.Path(a.proyecto).resolve()
items = proy / "_mesa_local" / "items"
visto_p = proy / "_mesa_local" / ".visto.json"
if not items.exists():
    raise SystemExit(f"{proy} no tiene _mesa_local/items (¿estas en la carpeta del proyecto?)")
visto = {} if a.todo or not visto_p.exists() else json.loads(visto_p.read_text(encoding="utf-8"))

CAMPOS = ["estado", "nota_estado", "prompt_es", "prompt_final", "consideraciones", "aditivos", "correcciones", "respuestas", "pedir_prompt", "motor_manual", "prompt_seedance", "prompt_minimax_h3", "reabierta", "ruta", "caras_chicas", "historial", "intencion_estado", "intenciones", "intenciones_log", "intencion_escena", "destino_elegido", "pedido_motor", "error_original"]


def familia(nota):
    """Etiqueta de una nota del director: familia de error y si ya habia leccion (entonces no se aplico) o falta proponerla."""
    if not nota or LEC.IGNORAR.match(nota.strip()):
        return ""
    fams = LEC.clasificar(nota)
    if not fams:
        return " [sin familia: ¿error nuevo? propon una]"
    db = LEC.cargar()
    out = []
    for f in fams[:3]:
        l = LEC.leccion_de(db, f)
        out.append(f"{f}: {l['id'] + ' YA EXISTIA, reescribela mas fuerte o aplicala' if l else 'SIN LECCION, propon una (lecciones.py --anadir)'}")
    return " [" + " | ".join(out) + "]"


def foto(d):
    f = {k: d.get(k) for k in CAMPOS}
    f["resultados"] = [{"path": r.get("path"), "v": r.get("v"), "estado": r.get("estado"), "nota": r.get("nota")} for r in d.get("resultados", [])]
    return f


def palabras(a_, b_):
    sm = difflib.SequenceMatcher(None, (a_ or "").split(), (b_ or "").split())
    mas, menos = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op in ("replace", "delete"):
            menos += (a_ or "").split()[i1:i2]
        if op in ("replace", "insert"):
            mas += (b_ or "").split()[j1:j2]
    return " ".join(mas), " ".join(menos)


nuevo = {}
salida = []
todas = PREP.cargar(items.parent.parent)
for p in sorted(items.glob("*.json"), key=lambda x: x.name):
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        continue
    d = d.get("data", d)
    cur = foto(d)
    nuevo[p.stem] = cur
    prev = visto.get(p.stem)
    cab = f"{p.stem}  [{d.get('fase', '')}] {d.get('titulo', '')}"
    if prev is None:
        if a.todo:
            pend = d.get("estado") in ("pendiente", "corregir") or any(r.get("estado") in ("pendiente", "corregir") for r in d.get("resultados", []))
            if pend:
                salida.append(f"{cab}\n   estado: {d.get('estado')} {d.get('nota_estado') or ''}")
        else:
            salida.append(f"{cab}\n   NUEVA tarjeta (estado {d.get('estado')})")
        continue
    lin = []
    if cur["estado"] != prev.get("estado") or cur["nota_estado"] != prev.get("nota_estado"):
        lin.append(f"   estado: {prev.get('estado')} -> {cur['estado']}" + (f" · nota: {cur['nota_estado']}" if cur["nota_estado"] else ""))
    if cur["prompt_es"] != prev.get("prompt_es"):
        mas, menos = palabras(prev.get("prompt_es"), cur["prompt_es"])
        lin.append("   PROMPT editado por el director:" + (f"\n      + {mas}" if mas else "") + (f"\n      - {menos}" if menos else ""))
    if cur["prompt_final"] != prev.get("prompt_final"):
        mas, menos = palabras(prev.get("prompt_final"), cur["prompt_final"])
        lin.append("   PROMPT FINAL editado por el director:" + (f"\n      + {mas}" if mas else "") + (f"\n      - {menos}" if menos else ""))
    if cur["pedir_prompt"] and cur["pedir_prompt"] != prev.get("pedir_prompt"):
        lin.append("   >>> PIDE QUE GENERES EL PROMPT (escribelo en prompt_final y pon pedir_prompt a 0)")
        av = PREP.aviso_prompt(d, todas)
        if av:
            lin.append("   " + av)
    for campo, nom in (("prompt_seedance", "SEEDANCE"), ("prompt_minimax_h3", "MINIMAX H3")):
        if cur[campo] != prev.get(campo):
            mas, menos = palabras(prev.get(campo), cur[campo])
            lin.append(f"   PROMPT {nom} editado por el director:" + (f"\n      + {mas}" if mas else "") + (f"\n      - {menos}" if menos else ""))
    if cur["reabierta"] and not prev.get("reabierta"):
        lin.append("   >>> REABIERTA: el director pidio cambios en una toma que estaba terminada (sigue marcada hasta que apruebe el clip nuevo)")
    elif prev.get("reabierta") and not cur["reabierta"]:
        lin.append("   reabierta cerrada: el director aprobo el clip nuevo")
    if cur["error_original"] != prev.get("error_original") and cur["error_original"]:
        eo = cur["error_original"]
        lin.append(f"   ERROR DEL ORIGINAL: decision {eo.get('decision') or 'por decidir'}" + (f" · {eo.get('nota')}" if eo.get("nota") else "") + f" ({eo.get('descripcion')})")
    for k in ("ruta", "destino_elegido", "pedido_motor", "caras_chicas", "motor_manual", "respuestas", "consideraciones", "aditivos", "correcciones"):
        if cur[k] != prev.get(k):
            lin.append(f"   {k}: {prev.get(k)!r} -> {cur[k]!r}")
    for x in (cur["historial"] or [])[len(prev.get("historial") or []):]:
        lin.append(f"   PEDIDO de cambio ({x.get('tipo')}{' v' + str(x['v']) if x.get('v') else ''}) [{', '.join(x.get('etq') or []) or 'sin etiqueta'}]: {x.get('nota') or '(sin nota)'}{familia(x.get('nota'))}")
    if cur["intencion_estado"] != prev.get("intencion_estado") and cur["intencion_estado"]:
        lin.append(f"   INTENCION: {prev.get('intencion_estado') or 'pendiente'} -> {cur['intencion_estado']}")
    for x in (cur["intenciones_log"] or [])[len(prev.get("intenciones_log") or []):]:
        por_actor = {(i.get("actor")): i for i in (cur["intenciones"] or [])}
        lin.append(f"   INTENCION CORREGIDA por el director ({', '.join(x.get('tipo') or []) or 'sin tipo'}) {', '.join(x.get('campos') or [])}: {x.get('nota') or '(sin nota)'}")
        for c in x.get("campos") or []:
            act, campo = c.split(".", 1)
            val = (cur["intencion_escena"] or {}).get(campo, "?") if act == "escena" else por_actor.get(act, {}).get(campo, "?")
            lin.append(f"      {c} ahora: {val}")
    pr = {(r["path"], r["v"]): r for r in prev.get("resultados", [])}
    for r in cur["resultados"]:
        q = pr.get((r["path"], r["v"]))
        if q is None:
            lin.append(f"   resultado nuevo v{r['v']} ({r['path']}): {r['estado']}" + (f" · {r['nota']}" if r["nota"] else ""))
        elif q["estado"] != r["estado"] or q["nota"] != r["nota"]:
            lin.append(f"   v{r['v']}: {q['estado']} -> {r['estado']}" + (f" · NOTA: {r['nota']}{familia(r['nota'])}" if r["nota"] else ""))
    if lin:
        salida.append(cab + "\n" + "\n".join(lin))
for k in set(visto) - set(nuevo):
    salida.append(f"{k}\n   tarjeta ELIMINADA")

print("\n\n".join(salida) if salida else "Sin cambios desde la ultima revision.")
if a.marcar:
    visto_p.write_text(json.dumps(nuevo, ensure_ascii=False), encoding="utf-8")
    print("\n(marcado como leido)")
