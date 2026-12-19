"""Marca una tirada como APROBADA (o corregir) en la mesa, leyendo la tarjeta VIVA y escribiendo por su API.

Por qué existe: con la mesa abierta, aprobar desde el chat no puede hacerse editando el fichero de la tarjeta (la mesa
pinta lo que tiene en memoria y la última escritura gana). Este script lee la tarjeta en `/api/state`, cambia SOLO el
`estado` de la tirada indicada y lo devuelve por `POST /api/doc/items/<id>`, después de verificarlo releyendo.

`--revuelve-prompt DESDE_V`: vuelve al prompt que realmente se usó en esa tirada (lo que la mesa guardó en su
resultado). Se usa cuando un arreglo empeoró la toma y se decide quedarse con la versión buena: sin esto, la tarjeta
quedaría con el prompt que ya no se usa y el siguiente que la abra la vuelve a estropear.

No toca nada más: ni el texto del prompt, ni los refs, ni otras tiradas.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>/herramientas/omni/marca_aprobado.py --id V_T02 --v 1
    python <repo>/herramientas/omni/marca_aprobado.py --id V_T06 --v 1 --otra-v 2 --otra-estado corregir \\
        --motivo "Anton 18 dic: la v1 enseñaba cuatro dedos, la v2 trae un microcorte" --revuelve-prompt 1
    python .../marca_aprobado.py --id V_T07 --v 2 --nota-estado "aprobada por Anton 18 dic (paquete arriba, 1:1)"
Con la mesa cerrada avisa y no hace nada.
"""
import argparse
import json
import pathlib
import time
import urllib.request

AP = argparse.ArgumentParser()
AP.add_argument("--id", required=True, help="id de la tarjeta (V_T02)")
AP.add_argument("--v", type=int, required=True, help="número de tirada que se aprueba")
AP.add_argument("--estado", default="aprobado")
AP.add_argument("--motivo", default="", help="quién y por qué (queda en la nota de la tirada)")
AP.add_argument("--otra-v", type=int, help="tirada a la que además se cambia el estado")
AP.add_argument("--otra-estado", default="corregir")
AP.add_argument("--revuelve-prompt", type=int, metavar="V", help="restaura el prompt usado por esa tirada")
AP.add_argument("--nota-estado", default="", help="nota que se pone en la tarjeta")
AP.add_argument("--card-estado", default="", help="estado de la tarjeta entera (p. ej. aprobado). Vacío: no lo toca")
AP.add_argument("--servidor", default="http://127.0.0.1:8765")
AP.add_argument("--mesa", default="_mesa_local")
A = AP.parse_args()

try:
    s = json.load(urllib.request.urlopen("%s/api/state" % A.servidor, timeout=10))
except Exception as e:
    print("la mesa no responde (%s). Con la mesa cerrada se aprueba en la página al reabrirla: no hago nada." % e)
    raise SystemExit(0)

card = None
for it in (s.get("items") or []):
    if it.get("id") == A.id:
        card = it
        break
if card is None:
    raise SystemExit("%s no está en la mesa" % A.id)

res = list(card.get("resultados") or [])
tgt = [r for r in res if r.get("v") == A.v]
if not tgt:
    raise SystemExit("%s no tiene tirada v%d (tiradas: %s)" % (A.id, A.v, [r.get("v") for r in res]))
nota = A.motivo or ("aprobada en el chat por Anton, %s" % time.strftime("%d %b"))
for r in res:
    if r.get("v") == A.v:
        r["estado"] = A.estado
        r["nota"] = nota
    if A.otra_v is not None and r.get("v") == A.otra_v:
        r["estado"] = A.otra_estado
        r["nota"] = A.motivo or "cambiada por %s" % nota

patch = {"resultados": res}
if A.nota_estado:
    patch["nota_estado"] = A.nota_estado
if A.card_estado:
    patch["estado"] = A.card_estado

if A.revuelve_prompt is not None:
    src = [r for r in res if r.get("v") == A.revuelve_prompt]
    viejo = (src[0].get("prompt") or "") if src else ""
    if not viejo:
        raise SystemExit("la tirada v%d no guarda su prompt en la mesa: no puedo revertir" % A.revuelve_prompt)
    if viejo == card.get("prompt_es"):
        print("el prompt de la tarjeta ya es el de la v%d: no hace falta revertir" % A.revuelve_prompt)
    else:
        patch["prompt_sustituido"] = card.get("prompt_es") or ""
        patch["prompt_es"] = viejo
        patch["prompt_de"] = ("revertido al prompt usado en la v%d (aprobada); el intento con %s queda en "
                             "prompt_sustituido" % (A.revuelve_prompt, "v%d" % A.otra_v if A.otra_v else "otras"))
        for f in (pathlib.Path(A.mesa) / "seed_video" / ("%s.json" % A.id.replace("V_", "")),):
            if f.is_file():
                d = json.loads(f.read_text(encoding="utf-8"))
                d["prompt_es"] = viejo
                d["upd"] = int(time.time() * 1000)
                f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
                print("spec %s revertida al prompt de la v%d" % (f.name, A.revuelve_prompt))

body = json.dumps({"op": "update", "data": dict(patch, upd=int(time.time() * 1000))},
                  ensure_ascii=False).encode("utf-8")
req = urllib.request.Request("%s/api/doc/items/%s" % (A.servidor, A.id), data=body,
                            headers={"Content-Type": "application/json"}, method="POST")
urllib.request.urlopen(req, timeout=20).read()

ok = False
for _ in range(3):
    time.sleep(1.2)
    s2 = json.load(urllib.request.urlopen("%s/api/state" % A.servidor, timeout=15))
    for it in (s2.get("items") or []):
        if it.get("id") != A.id:
            continue
        got = {r.get("v"): r.get("estado") for r in (it.get("resultados") or [])}
        if got.get(A.v) == A.estado:
            ok = True
            print("%s: v%s -> %s | %s" % (A.id, A.v, A.estado,
                                          "prompt revertido a v%d" % A.revuelve_prompt if "prompt_es" in patch else
                                          "prompt intacto"))
            if A.otra_v is not None:
                print("   v%s -> %s" % (A.otra_v, got.get(A.otra_v)))
            raise SystemExit(0)
        break
if not ok:
    raise SystemExit("AVISO: la mesa no reflejó el cambio; revisa la página (Ctrl+F5) o hazlo en ella.")
