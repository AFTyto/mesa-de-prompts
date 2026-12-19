r"""Seedance 2.5 Pro por Magnific SIN node (mismo flujo que .claude/skills/ia-drama/scripts/seedance.mjs, en Python). Genera un lote en paralelo.
Uso (desde la raiz del repo): python herramientas\video\seedance_lote.py <lote.json> [--solo T10]
lote.json = lista de {key, out, prompt, refs:[png...], resolution:"720p", duration:4}. Las refs se citan en el prompt como @Image1, @Image2...
Sube cada ref a Magnific (URL temporal), lanza la tarea, espera y baja el mp4 a `out` (si ya existe, lo salta: no se paga dos veces). Sin musica; sin efectos de sonido salvo que el job lleve "sound_effects": true (con true Seedance genera la VOZ del dialogo: sin eso el mp4 sale MUDO).
La clave MAGNIFIC_API_KEY se lee del entorno o de la variable de usuario de Windows; nunca se imprime. Coste estimado ~0,55 $/s a 720p (la API no lo devuelve)."""
import json
import os
import pathlib
import sys
import threading
import time
import urllib.request

key = os.environ.get("MAGNIFIC_API_KEY")
if not key:
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
        key = winreg.QueryValueEx(k, "MAGNIFIC_API_KEY")[0]
BASE = "https://api.magnific.com"
H = {"x-magnific-api-key": key, "content-type": "application/json"}


def api(path, data=None, method=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(data).encode() if data is not None else None, headers=H, method=method or ("POST" if data is not None else "GET"))
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} {path}: {e.read().decode()[:400]}")


def subir(ruta):
    p = pathlib.Path(ruta)
    ct = "image/png" if p.suffix.lower() == ".png" else "image/jpeg"
    j = api("/v1/ai/uploads/request-url", {"files": [{"filename": p.name, "content_type": ct}]})
    f = ((j.get("data") or j).get("files"))[0]
    req = urllib.request.Request(f["upload_url"], data=p.read_bytes(), headers=f["headers"], method="PUT")
    urllib.request.urlopen(req, timeout=120).read()
    return f["asset_url"]


def una(job):
    out = pathlib.Path(job["out"])
    if out.exists():
        print("SKIP", job["key"], "(ya existe)", flush=True)
        return
    path = f"/v1/ai/video/seedance-2-5-pro-{job.get('resolution', '720p')}"
    urls = [subir(r) for r in job["refs"]]
    body = {"prompt": job["prompt"], "reference_images": urls, "duration": int(job.get("duration", 4)), "aspect_ratio": "social_story_9_16",
            "camera_fixed": False, "seed": -1, "sound_effects": bool(job.get("sound_effects", False)), "no_music": True, "output_format": "mp4"}
    j = api(path, body)
    tid = (j.get("data") or j).get("task_id")
    if not tid:
        print("FAIL", job["key"], json.dumps(j)[:400], flush=True)
        return
    print("SUBMITTED", job["key"], tid, flush=True)
    t0 = time.time()
    while time.time() - t0 < 1500:
        time.sleep(10)
        d = (api(f"{path}/{tid}").get("data")) or {}
        st = str(d.get("status", ""))
        if "COMPLETED" in st.upper():
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(urllib.request.urlopen(d["generated"][0], timeout=300).read())
            print("OK", job["key"], out, f"{int(time.time()-t0)}s", flush=True)
            return
        if "FAILED" in st.upper() or "ERROR" in st.upper():
            print("FAIL", job["key"], json.dumps(d)[:400], flush=True)
            return
    print("FAIL", job["key"], "timeout", tid, flush=True)


jobs = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
if "--solo" in sys.argv:
    s = sys.argv[sys.argv.index("--solo") + 1]
    jobs = [j for j in jobs if s in j["key"]]
ts = [threading.Thread(target=lambda j=j: una(j)) for j in jobs]
[t.start() for t in ts]
[t.join() for t in ts]
print("DONE", len(jobs), "jobs, ~$%.2f estimado" % sum(0.55 * int(j.get("duration", 4)) for j in jobs))
