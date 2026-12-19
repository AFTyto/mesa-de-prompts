"""Cambia la duración con la que se genera una toma (sin tocar el corte real del montaje).

Para qué: cuando una toma no sale porque "son muchas acciones para el tiempo que tiene", la solución es dar aire al
motor y cortar después en Premiere. Este script sube `duracion` en la tarjeta y en su spec (eso es lo que lee
`generar_tomas.py`), y **guarda el corte real** en `corte_real_s` para que al montar se sepa hasta dónde hay que
recortar. No toca `mapa_guion_cortes.json`: el corte real manda en el montaje.

`generar_tomas.py` redondea hacia arriba y admite 3-15 s. El coste se calcula con su misma tarifa (0,07 USD/s a 720p)
y se imprime antes y después.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>/herramientas/omni/alargar_toma.py --id V_T01 --duracion 8
    python .../alargar_toma.py --id V_T01 --duracion 8 --motivo "Anton 18 dic: muchas acciones para 4,8 s"
    python .../alargar_toma.py --id V_T01            # solo informa de qué hay ahora
Con la mesa abierta empuja el cambio por su API y lo verifica. Para volver al corte real: --duracion <corte_real_s>.
"""
import argparse
import json
import pathlib
import time
import urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--id", required=True, help="id de la tarjeta (V_T01)")
ap.add_argument("--duracion", type=float, help="segundos con los que se genera (3-15)")
ap.add_argument("--motivo", default="", help="quién lo decidió y por qué (queda en la tarjeta)")
ap.add_argument("--mesa", default="_mesa_local")
ap.add_argument("--servidor", default="http://127.0.0.1:8765")
a = ap.parse_args()

MESA = pathlib.Path(a.mesa)
CARD = MESA / "items" / ("%s.json" % a.id)
if not CARD.is_file():
    raise SystemExit("no existe la tarjeta %s" % CARD)
card = json.loads(CARD.read_text(encoding="utf-8"))
if isinstance(card.get("data"), dict):
    card = card["data"]

mapa_p = pathlib.Path("mapa_guion_cortes.json")
corte = None
if mapa_p.is_file():
    tid = a.id.replace("V_", "")
    for c in (json.loads(mapa_p.read_text(encoding="utf-8")) or []):
        if str(c.get("corte")) == tid:
            corte = c
            break
real = round((corte or {}).get("dur") or 0, 4)

actual = float(card.get("duracion") or real)
if a.duracion is None:
    print("%s: duracion de generación %s s | corte real del montaje %s s" % (a.id, actual, real or "?"))
    raise SystemExit(0)

d = float(a.duracion)
if not 3 <= d <= 15:
    raise SystemExit("la mesa genera de 3 a 15 s (generar_tomas.py): %s no" % d)
if real and d < real:
    raise SystemExit("%s: %s s es MENOS que el corte real (%s s): no se puede generar más corto que el corte"
                     % (a.id, d, real))

tarifa = 0.07 if card.get("ruta") == "api720" else 0.07 * 1931 / 5792
print("%s: %s s -> %s s (corte real %s s: se recorta en montaje) | coste de esta tirada ~%.2f USD"
      % (a.id, actual, d, real or "?", d * tarifa))

patch = {"duracion": d, "corte_real_s": real,
         "duracion_nota": (a.motivo or "decidido en el chat") + " (%s)" % time.strftime("%d %b")}
for f in (CARD, MESA / "seed_video" / ("%s.json" % a.id.replace("V_", ""))):
    if not f.is_file():
        continue
    dd = json.loads(f.read_text(encoding="utf-8"))
    dd.update(dict(patch, upd=int(time.time() * 1000)))
    f.write_text(json.dumps(dd, ensure_ascii=False, indent=2), encoding="utf-8")
    print("escrito en %s" % f)

try:
    urllib.request.urlopen("%s/api/state" % a.servidor, timeout=6).read()
except Exception:
    print("la mesa no responde: el disco es la fuente.")
    raise SystemExit(0)
try:
    req = urllib.request.Request("%s/api/doc/items/%s" % (a.servidor, a.id),
                                data=json.dumps({"op": "update", "data": dict(patch, upd=int(time.time() * 1000))},
                                                ensure_ascii=False).encode("utf-8"),
                                headers={"Content-Type": "application/json"}, method="POST")
    urllib.request.urlopen(req, timeout=15).read()
    for intento in range(3):
        time.sleep(1.5)
        s = json.load(urllib.request.urlopen("%s/api/state" % a.servidor, timeout=15))
        for it in (s.get("items") or []):
            if it.get("id") == a.id and float(it.get("duracion") or 0) == d:
                print("comprobado en la mesa: duracion %s s" % d)
                raise SystemExit(0)
    print("AVISO: escrito en el disco, la mesa no lo refleja; reiniciar la mesa y Ctrl+F5.")
except SystemExit:
    raise
except Exception as e:
    print("AVISO: la mesa no aceptó el cambio (%s); el disco sí está actualizado." % e)
