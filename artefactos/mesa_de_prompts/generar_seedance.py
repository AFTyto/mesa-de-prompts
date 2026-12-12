r"""Mesa de prompts - genera UNA toma de video con Seedance 2.5 Pro por Magnific y la registra en la tarjeta (via 'seedance').
La lanza Claude a mano (no hay lanzador automatico): cuando Anton pulsa «Pedir a Claude: Seedance» en una tarjeta, la tarjeta queda con `pedido_motor: seedance` y Claude la genera con esto.

Uso (desde trabajo/videos/<Vxx>/):
  python <repo>\herramientas\artefactos\mesa_de_prompts\generar_seedance.py V_T04 [--res 720p|1080p|480p] [--duracion 9] [--prompt-archivo ruta.txt] [--refs a.png,b.png,c.png]
Sin --prompt-archivo usa el prompt_es de la tarjeta; sin --refs usa las refs de la tarjeta (primera = frame inicial; Seedance las cita como @Image1.. en el orden dado).
Genera con `node seedance.mjs` (skill ia-drama; endpoint /v1/ai/video/seedance-2-5-pro-<res>; clave MAGNIFIC_API_KEY del .env, nunca se imprime), baja el MP4 a TAKES/<T>_sd_v<N>.mp4,
saca los tiempos de palabra (palabras_toma.py), y anade el resultado a la tarjeta (via seedance, estado pendiente) por la API de la mesa.
Coste de referencia medido el 19 oct 2026: 1080p = 8.105 creditos por clip de 10 s (~$0,97/s); 720p y 480p cuestan menos. La API no devuelve el coste: se estima por segundo."""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import datetime
import json
import pathlib
import subprocess
import sys
import time
import urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("id")
ap.add_argument("--res", default="720p")
ap.add_argument("--duracion", type=int)
ap.add_argument("--prompt-archivo")
ap.add_argument("--refs")
ap.add_argument("--servidor", default="http://127.0.0.1:8765")
a = ap.parse_args()
PROY = pathlib.Path(".").resolve()
REPO = PROY.parents[2]
SD = REPO / ".claude" / "skills" / "ia-drama" / "scripts" / "seedance.mjs"
PAL = REPO / "herramientas" / "audio" / "palabras_toma.py"
USD_S = {"1080p": 0.97, "720p": 0.55, "480p": 0.30}   # estimacion; 1080p medido, el resto aproximado


def leer():
    return json.loads((PROY / "_mesa_local" / "items" / f"{a.id}.json").read_text(encoding="utf-8"))


def actualizar(patch):
    patch = dict(patch, upd=int(time.time() * 1000), _sin_sync=True)
    req = urllib.request.Request(f"{a.servidor}/api/doc/items/{a.id}", data=json.dumps({"op": "update", "data": patch}).encode("utf-8"),
                                 headers={"Content-Type": "application/json"}, method="POST")
    urllib.request.urlopen(req, timeout=10).read()


d = leer()
tid = a.id[2:]
prompt = pathlib.Path(a.prompt_archivo).read_text(encoding="utf-8") if a.prompt_archivo else d["prompt_es"]
refs = a.refs.split(",") if a.refs else [r["path"] for r in d["refs"]]
dur = a.duracion or int(d.get("duracion") or 8)
n = max([r.get("v", 0) for r in d.get("resultados", [])] + [0]) + 1
out = f"TAKES/{tid}_sd_v{n}.mp4"
spec = {"prompt": prompt, "refs": refs, "duration": dur, "res": a.res, "ar": "social_story_9_16", "no_music": True, "sound_effects": True}
sf = PROY / "TAKES" / "_jobs" / f"{tid}_sd_v{n}.json"
sf.parent.mkdir(parents=True, exist_ok=True)
sf.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
actualizar({"gen_estado": "generando", "gen_error": "", "pedido_motor": "seedance", "gen_desde": int(time.time())})
print(f"[{tid}] Seedance 2.5 Pro {a.res} {dur} s -> {out}", flush=True)
def clave():
    """MAGNIFIC_API_KEY: entorno, variable de usuario de Windows (donde la tiene Anton) o .env; nunca se imprime."""
    import os
    v = os.environ.get("MAGNIFIC_API_KEY")
    if v:
        return v
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            v = winreg.QueryValueEx(k, "MAGNIFIC_API_KEY")[0]
            if v:
                return v
    except Exception:
        pass
    for l in (REPO / ".env").read_text(encoding="utf-8").splitlines():
        if l.startswith("MAGNIFIC_API_KEY=") and l.split("=", 1)[1].strip():
            return l.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("falta MAGNIFIC_API_KEY (variable de usuario o .env)")


KEY = clave()
BASE = "https://api.magnific.com"


def http(metodo, url, cuerpo=None, cab=None, crudo=False):
    h = {"x-magnific-api-key": KEY, "content-type": "application/json"} if url.startswith(BASE) else {}
    h.update(cab or {})
    data = cuerpo if isinstance(cuerpo, (bytes, type(None))) else json.dumps(cuerpo).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=h, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            b = r.read()
            return b if crudo else json.loads(b.decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} {url.split('?')[0][-60:]}: {e.read()[:400].decode('utf-8', 'ignore')}")


def subir(ruta):
    j = http("POST", BASE + "/v1/ai/uploads/request-url", {"files": [{"filename": pathlib.Path(ruta).name, "content_type": "image/png"}]})
    f = (j.get("data", j).get("files"))[0]
    http("PUT", f["upload_url"], (PROY / ruta).read_bytes(), f.get("headers") or {}, crudo=True)
    return f["asset_url"]


salida = ""
try:
    urls = [subir(r) for r in refs]
    ruta_api = f"/v1/ai/video/seedance-2-5-pro-{a.res}"
    cuerpo = {"prompt": prompt, "reference_images": urls, "duration": dur, "aspect_ratio": "social_story_9_16", "camera_fixed": False, "seed": -1,
              "sound_effects": True, "no_music": True, "output_format": "mp4"}
    j = http("POST", BASE + ruta_api, cuerpo)
    tarea = (j.get("data") or j).get("task_id")
    if not tarea:
        raise RuntimeError("sin task_id: " + json.dumps(j)[:300])
    print("task", tarea, ruta_api, flush=True)
    t0 = time.time()
    while True:
        time.sleep(10)
        dd = http("GET", f"{BASE}{ruta_api}/{tarea}").get("data") or {}
        st = str(dd.get("status", ""))
        if "COMPLETED" in st.upper():
            (PROY / out).write_bytes(http("GET", dd["generated"][0], crudo=True))
            print("OK", out, f"{time.time() - t0:.0f} s", flush=True)
            break
        if "FAILED" in st.upper() or "ERROR" in st.upper():
            raise RuntimeError("fallo: " + json.dumps(dd)[:400])
        if time.time() - t0 > 1500:
            raise RuntimeError("timeout " + tarea)
except Exception as e:
    salida = str(e)
    print("ERROR", salida[-500:], flush=True)
if not (PROY / out).exists():
    actualizar({"gen_estado": "error", "gen_error": "Seedance no generó la toma: " + salida[-500:]})
    sys.exit(1)
pr = subprocess.run([sys.executable, str(PAL), out], capture_output=True, text=True)
palabras = (pr.stdout or "").strip()
nota = "Seedance 2.5 Pro (Magnific) " + a.res + ". Palabras detectadas: " + (" ".join(l.split()[-1] for l in palabras.splitlines()[1:]) or "ninguna") + ". Falta tu juicio de acting, mirada y voz."
res = {"path": out, "v": n, "origen": "prompt", "estado": "pendiente", "nota": nota, "prompt": prompt, "via": "seedance", "res": a.res,
       "coste_usd": round(dur * USD_S.get(a.res, 0.97), 2), "fecha": datetime.date.today().isoformat()}
actual = leer()
actualizar({"resultados": actual.get("resultados", []) + [res], "gen_estado": "ok", "gen_error": "", "pedido_motor": ""})
print(f"[{tid}] OK v{n}\n{palabras}", flush=True)
