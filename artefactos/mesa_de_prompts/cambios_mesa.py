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
import argparse
import difflib
import json
import pathlib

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

CAMPOS = ["estado", "nota_estado", "prompt_es", "prompt_final", "consideraciones", "aditivos", "correcciones", "respuestas", "pedir_prompt", "motor_manual", "prompt_seedance", "prompt_minimax_h3"]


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
    for campo, nom in (("prompt_seedance", "SEEDANCE"), ("prompt_minimax_h3", "MINIMAX H3")):
        if cur[campo] != prev.get(campo):
            mas, menos = palabras(prev.get(campo), cur[campo])
            lin.append(f"   PROMPT {nom} editado por el director:" + (f"\n      + {mas}" if mas else "") + (f"\n      - {menos}" if menos else ""))
    for k in ("motor_manual", "respuestas", "consideraciones", "aditivos", "correcciones"):
        if cur[k] != prev.get(k):
            lin.append(f"   {k}: {prev.get(k)!r} -> {cur[k]!r}")
    pr = {(r["path"], r["v"]): r for r in prev.get("resultados", [])}
    for r in cur["resultados"]:
        q = pr.get((r["path"], r["v"]))
        if q is None:
            lin.append(f"   resultado nuevo v{r['v']} ({r['path']}): {r['estado']}" + (f" · {r['nota']}" if r["nota"] else ""))
        elif q["estado"] != r["estado"] or q["nota"] != r["nota"]:
            lin.append(f"   v{r['v']}: {q['estado']} -> {r['estado']}" + (f" · NOTA: {r['nota']}" if r["nota"] else ""))
    if lin:
        salida.append(cab + "\n" + "\n".join(lin))
for k in set(visto) - set(nuevo):
    salida.append(f"{k}\n   tarjeta ELIMINADA")

print("\n\n".join(salida) if salida else "Sin cambios desde la ultima revision.")
if a.marcar:
    visto_p.write_text(json.dumps(nuevo, ensure_ascii=False), encoding="utf-8")
    print("\n(marcado como leido)")
