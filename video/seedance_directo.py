r"""Seedance 2.5 Pro (Magnific) SIN mesa de prompts: una toma suelta a partir de un frame inicial y referencias.

Uso (desde la raiz del repo o cualquier carpeta):
    python herramientas\video\seedance_directo.py --prompt-archivo p.txt --refs a.png,b.png --salida salida.mp4 [--res 720p] [--duracion 4]
`--refs`: la primera es el frame inicial; en el prompt se citan como @Image1, @Image2... en ese orden. Las rutas de refs son relativas a donde se lanza.
Endpoint /v1/ai/video/seedance-2-5-pro-<res>; la clave MAGNIFIC_API_KEY se lee del entorno, de la variable de usuario de Windows o de .env
(nunca se imprime). La API no devuelve el coste: se estima por segundo (720p ~ $0,55/s, 1080p ~ $0,97/s, 480p ~ $0,30/s) y se dice antes de lanzar.
"""
import argparse
import json
import os
import pathlib
import time
import urllib.error
import urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--prompt-archivo", required=True)
ap.add_argument("--refs", required=True)
ap.add_argument("--salida", required=True)
ap.add_argument("--res", default="720p", choices=["480p", "720p", "1080p"])
ap.add_argument("--duracion", type=int, default=4)
a = ap.parse_args()

USD_S = {"1080p": 0.97, "720p": 0.55, "480p": 0.30}
BASE = "https://api.magnific.com"


def clave():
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
    here = pathlib.Path(__file__).resolve()
    envf = next((p / ".env" for p in here.parents if (p / ".env").exists()), None)
    if envf:
        for l in envf.read_text(encoding="utf-8").splitlines():
            if l.startswith("MAGNIFIC_API_KEY=") and l.split("=", 1)[1].strip():
                return l.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("falta MAGNIFIC_API_KEY (variable de usuario o .env)")


KEY = clave()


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
    http("PUT", f["upload_url"], pathlib.Path(ruta).read_bytes(), f.get("headers") or {}, crudo=True)
    return f["asset_url"]


prompt = pathlib.Path(a.prompt_archivo).read_text(encoding="utf-8").strip()
refs = [r.strip() for r in a.refs.split(",") if r.strip()]
out = pathlib.Path(a.salida)
out.parent.mkdir(parents=True, exist_ok=True)
print(f"Seedance 2.5 Pro {a.res} {a.duracion} s, {len(refs)} refs; coste estimado ~ ${a.duracion * USD_S[a.res]:.2f}", flush=True)
try:
    urls = [subir(r) for r in refs]
    ruta_api = f"/v1/ai/video/seedance-2-5-pro-{a.res}"
    cuerpo = {"prompt": prompt, "reference_images": urls, "duration": a.duracion, "aspect_ratio": "social_story_9_16", "camera_fixed": False,
              "seed": -1, "sound_effects": True, "no_music": True, "output_format": "mp4"}
    j = http("POST", BASE + ruta_api, cuerpo)
    tarea = (j.get("data") or j).get("task_id")
    if not tarea:
        raise RuntimeError("sin task_id: " + json.dumps(j)[:300])
    print("task", tarea, flush=True)
    t0 = time.time()
    while True:
        time.sleep(10)
        dd = http("GET", f"{BASE}{ruta_api}/{tarea}").get("data") or {}
        st = str(dd.get("status", ""))
        if "COMPLETED" in st.upper():
            out.write_bytes(http("GET", dd["generated"][0], crudo=True))
            print("OK", out, f"{time.time() - t0:.0f} s", flush=True)
            break
        if "FAILED" in st.upper() or "ERROR" in st.upper():
            raise RuntimeError("fallo: " + json.dumps(dd)[:400])
        if time.time() - t0 > 1500:
            raise RuntimeError("timeout " + tarea)
except Exception as e:
    print("ERROR", str(e)[-500:], flush=True)
    raise SystemExit(1)
