"""Empuja a la mesa (por su API) campos que se han escrito en el disco de la tarjeta.

Para usar DESPUÉS de cualquier parche que escriba `_mesa_local/items/V_T*.json` a mano con la mesa abierta. Motivo: la
mesa pinta y guarda lo que tiene en memoria (`POST /api/doc/items/<id>`); si otro proceso escribe el fichero mientras
el servidor está vivo, la última escritura gana y el prompt nuevo puede desaparecer de la página (o el prompt viejo
volver). Esto manda el valor del disco a la API y después **verifica** releyendo `/api/state`.

No inventa nada: solo copia los campos que le passes, tal cual están en el disco.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>/herramientas/omni/push_tarjeta_api.py --id V_T01 --campos prompt_es
    python .../push_tarjeta_api.py --id V_T01 --campos prompt_es refs        # varios campos
    python .../push_tarjeta_api.py --id V_T01 --campos prompt_es --secar     # también escribe su spec seed_video
Con la mesa cerrada avisa y no hace nada (el disco ya es la fuente). Después, en la página abierta: Ctrl+F5.
"""
import argparse
import json
import pathlib
import time
import urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--id", required=True, help="id de la tarjeta (V_T01)")
ap.add_argument("--campos", nargs="+", required=True, help="campos a empujar, tal cual están en el disco")
ap.add_argument("--mesa", default="_mesa_local")
ap.add_argument("--servidor", default="http://127.0.0.1:8765")
ap.add_argument("--secar", action="store_true", help="escribe también esos campos en _mesa_local/seed_video/<T>.json")
a = ap.parse_args()

CARD = pathlib.Path(a.mesa) / "items" / ("%s.json" % a.id)
if not CARD.is_file():
    raise SystemExit("no existe la tarjeta %s" % CARD)
disk = json.loads(CARD.read_text(encoding="utf-8"))
if isinstance(disk.get("data"), dict):
    disk = disk["data"]
patch = {}
for c in a.campos:
    if c not in disk:
        raise SystemExit("el campo %s no está en la tarjeta (¿el parche no se aplicó?)" % c)
    patch[c] = disk[c]

try:
    urllib.request.urlopen("%s/api/state" % a.servidor, timeout=6).read()
except Exception as e:
    print("la mesa no responde (%s): el disco es la fuente, no hace falta empujar nada." % e)
    raise SystemExit(0)

if a.secar:
    spec = pathlib.Path(a.mesa) / "seed_video" / ("%s.json" % (a.id.replace("V_", "")))
    if spec.is_file():
        d = json.loads(spec.read_text(encoding="utf-8"))
        d.update(patch)
        d["upd"] = int(time.time() * 1000)
        spec.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        print("spec %s actualizada" % spec)

body = json.dumps({"op": "update", "data": dict(patch, upd=int(time.time() * 1000))},
                  ensure_ascii=False).encode("utf-8")
req = urllib.request.Request("%s/api/doc/items/%s" % (a.servidor, a.id), data=body,
                            headers={"Content-Type": "application/json"}, method="POST")
urllib.request.urlopen(req, timeout=15).read()

ok = False
for intento in range(3):
    time.sleep(1.5)
    s = json.load(urllib.request.urlopen("%s/api/state" % a.servidor, timeout=15))
    for it in (s.get("items") or []):
        if it.get("id") == a.id:
            if all(json.dumps(it.get(c), ensure_ascii=False) == json.dumps(patch[c], ensure_ascii=False)
                   for c in a.campos):
                ok = True
            break
print("%s: campos empujados a la mesa por API (%s) | comprobado en /api/state: %s"
      % (a.id, ", ".join(a.campos), "SÍ coinciden" if ok else "NO -> revisa la tarjeta, puede haber otra "
         "escritura viva"))
if not ok:
    raise SystemExit(1)
