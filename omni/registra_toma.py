"""Vuelve a registrar una toma ya generada en su tarjeta de la mesa (y avisa por qué la mesa no la pinta).

Pasó en V28 con T01 v3: `generar_tomas.py` terminó bien (`TAKES/T01_v3.mp4` y su STT están), pero la tarjeta
`_mesa_local/items/V_T01.json` se quedó con solo v1 y v2, y Anton no lo veía en la mesa. La razón: la mesa escribe
sus tarjetas por su API (`POST /api/doc/items/<id>`), y cuando un fichero de tarjeta se escribe a mano mientras el
servidor está abierto, la última escritura gana y el resultado registrado por la mesa se pierde.

Esta herramienta no genera nada: lee lo que ya está en el proyecto y lo vuelve a registrar.

  - la salida y su resolución: `TAKES/_jobs/<T>_v<N>.json`
  - el coste, con la misma tarifa de `generar_tomas.py` (0,07 USD/s a 720p)
  - el prompt que se envió: el del job (si no, el `prompt_es` de la tarjeta)
  - el estado: `pendiente` (lo aprueba el director mirando; nunca lo pone esta herramienta)

Escribe por la API de la mesa si responde (para que la página y el disco queden iguales) y si no, escribe la tarjeta
directamente. Después comprueba volviendo a leer. Con el servidor abierto y la página ya pintada, puede hacer falta
`REINICIAR_MESA.ps1` y Ctrl+F5.

Uso (desde trabajo/videos/<Vxx>/, p. ej. trabajo/videos/cayenne/V28/):
    python <repo>/herramientas/omni/registra_toma.py --id V_T01 --v 3 [--nota "qué se cambió en esta tirada"]
    python <repo>/herramientas/omni/registra_toma.py --id V_T01            # --v = la más alta sin registrar
    python <repo>/herramientas/omni/registra_toma.py --id V_T01 --v 3 --comprobar   # solo mira si está
"""
import argparse
import json
import pathlib
import re
import time
import urllib.request

TARIFA = 0.07          # USD por segundo a 720p (la misma de generar_tomas.py)
FACTOR_360 = 1931 / 5792

ap = argparse.ArgumentParser()
ap.add_argument("--id", required=True, help="id de la tarjeta (V_T01)")
ap.add_argument("--v", type=int, help="número de tirada (default: la más alta del proyecto que no esté registrada)")
ap.add_argument("--mesa", default="_mesa_local")
ap.add_argument("--items", default="items", help="subcarpeta de las tarjetas dentro de --mesa")
ap.add_argument("--servidor", default="http://127.0.0.1:8765")
ap.add_argument("--nota", default="")
ap.add_argument("--comprobar", action="store_true", help="solo dice si está registrada, no escribe")
a = ap.parse_args()

MESA = pathlib.Path(a.mesa)
CARD = MESA / a.items / ("%s.json" % a.id)
if not CARD.is_file():
    raise SystemExit("no existe la tarjeta %s" % CARD)
card = json.loads(CARD.read_text(encoding="utf-8"))
if "data" in card and isinstance(card["data"], dict):
    card = card["data"]

tid = re.sub(r"^V_", "", a.id)
res = card.get("resultados") or []
hechas = {int(r.get("v") or 0) for r in res}

# las tiradas que existen en el proyecto: por sus jobs y por sus mp4
jobs = {}
for p in sorted(pathlib.Path("TAKES/_jobs").glob("%s_v*.json" % tid)):
    m = re.search(r"_v(\d+)\.json$", p.name)
    if m:
        jobs[int(m.group(1))] = p
for p in sorted(pathlib.Path("TAKES").glob("%s_v*.mp4" % tid)):
    m = re.search(r"_v(\d+)\.mp4$", p.name)
    if m and int(m.group(1)) not in jobs:
        jobs[int(m.group(1))] = None

if not jobs:
    raise SystemExit("no hay ninguna tirada de %s en TAKES/" % tid)
if a.v is None:
    pendientes = [vv for vv in sorted(jobs) if vv not in hechas]
    if not pendientes:
        print("%s: todas las tiradas registradas (%s)" % (a.id, sorted(hechas)))
        raise SystemExit(0)
    v = pendientes[-1]

if v in hechas:
    print("%s v%d: ya está registrada en la tarjeta" % (a.id, v))
    raise SystemExit(0)

job_p = jobs.get(v)
job = json.loads(job_p.read_text(encoding="utf-8"))["jobs"][0] if job_p else {}
out = job.get("out") or "TAKES/%s_v%d.mp4" % (tid, v)
if not pathlib.Path(out).is_file():
    raise SystemExit("no existe la salida %s: no se puede registrar" % out)

dur = int(job.get("duration") or 0)
resolucion = job.get("resolution") or "720p"
usd = round(dur * (TARIFA if resolucion == "720p" else TARIFA * FACTOR_360), 2)
prompt = job.get("prompt") or card.get("prompt_es") or ""

nuevo = {"path": out, "v": v, "origen": "prompt", "estado": "pendiente", "nota": a.nota,
         "prompt": prompt, "via": "api", "res": resolucion, "coste_usd": usd,
         "fecha": time.strftime("%Y-%m-%d")}
stt = MESA / "stt" / ("%s_v%d.json" % (a.id, v))
if stt.is_file():
    nuevo["stt_file"] = str(stt)      # el stt completo lo escribe transcribir_tomas.py sobre la tarjeta

print("%s v%d -> %s | %s | %s s | %s USD" % (a.id, v, out, resolucion, dur, usd))
if a.comprobar:
    print("NO está en la tarjeta (no he escrito nada)")
    raise SystemExit(0)

try:
    body = json.dumps({"op": "update",
                       "data": {"resultados": res + [nuevo], "upd": int(time.time() * 1000)}},
                      ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request("%s/api/doc/items/%s" % (a.servidor, a.id), data=body,
                                headers={"Content-Type": "application/json"}, method="POST")
    urllib.request.urlopen(req, timeout=10).read()
    via = "la API de la mesa"
except Exception as e:
    d = json.loads(CARD.read_text(encoding="utf-8"))
    d.setdefault("resultados", []).append(dict(nuevo, upd=int(time.time() * 1000)))
    CARD.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    via = "la tarjeta a mano (la mesa no respondió: %s)" % e

for intento in range(3):
    time.sleep(1.5)
    try:
        s = json.load(urllib.request.urlopen("%s/api/state" % a.servidor, timeout=10))
        items = s.get("items") or (s.get("data", {}) or {}).get("items") or []
        for it in items:
            if it.get("id") == a.id:
                vs = [r.get("v") for r in (it.get("resultados") or [])]
                print("comprobado en la mesa (%s): tiradas %s" % (via, vs))
                if v in vs:
                    print("OK: ya aparece. En la página abierta hay que recargar con Ctrl+F5.")
                    raise SystemExit(0)
    except SystemExit:
        raise
    except Exception:
        pass
    disk = json.loads(CARD.read_text(encoding="utf-8"))
    if v in {int(r.get("v") or 0) for r in (disk.get("resultados") or [])}:
        print("comprobado en el disco (%s): v%d registrado. La mesa en pantalla: reiniciar con REINICIAR_MESA.ps1 "
              "y Ctrl+F5." % (via, v))
        raise SystemExit(0)
print("AVISO: escrito por %s, pero la mesa sigue sin mostrarlo. Reiniciar la mesa: REINICIAR_MESA.ps1 y Ctrl+F5 "
      "en la página." % via)
