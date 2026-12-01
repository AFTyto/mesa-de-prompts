"""Genera UN clip con Seedance 2.5 Pro por Magnific (reference-to-video) sin node: version Python de .claude/skills/ia-drama/scripts/seedance.mjs.
uso (desde la raiz del repo): python herramientas/video/seedance_magnific.py --prompt-archivo p.txt --refs a.jpg,b.jpg,c.jpg --duracion 15 --res 720p --out ruta/clip.mp4
Las refs se suben a Magnific (URL publica) y se citan en el prompt como @Image1..@ImageN en el orden dado. No musica, con efectos de sonido, 9:16.
Clave MAGNIFIC_API_KEY: entorno / variable de usuario de Windows / .env; nunca se imprime. Coste estimado (la API no lo devuelve): 720p ~0,55 USD/s, 1080p ~0,97 USD/s."""
import argparse, json, mimetypes, os, pathlib, sys, time, urllib.request, urllib.error

ap = argparse.ArgumentParser()
ap.add_argument("--prompt-archivo", required=True); ap.add_argument("--refs", default=""); ap.add_argument("--out", required=True)
ap.add_argument("--duracion", type=int, default=10); ap.add_argument("--res", default="720p", choices=["480p", "720p", "1080p"])
ap.add_argument("--ar", default="social_story_9_16"); ap.add_argument("--dry", action="store_true")
a = ap.parse_args()
BASE = "https://api.magnific.com/v1/ai"
USD = {"480p": 0.30, "720p": 0.55, "1080p": 0.97}[a.res]
print(f"Seedance 2.5 Pro {a.res} {a.duracion} s | coste estimado ~{USD * a.duracion:.2f} USD")
if a.dry: sys.exit(0)

def clave():
    k = os.environ.get("MAGNIFIC_API_KEY")
    if k: return k
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as r: return winreg.QueryValueEx(r, "MAGNIFIC_API_KEY")[0]
    except Exception: pass
    env = pathlib.Path(__file__).resolve().parents[2] / ".env"
    for l in env.read_text(encoding="utf-8-sig").splitlines():
        if l.startswith("MAGNIFIC_API_KEY="): return l.split("=", 1)[1].strip().strip("\"'")
    sys.exit("Falta MAGNIFIC_API_KEY")
H = {"x-magnific-api-key": clave(), "content-type": "application/json"}

def api(path, body=None, method=None):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None, headers=H, method=method or ("POST" if body is not None else "GET"))
    try: return json.loads(urllib.request.urlopen(req, timeout=120).read())
    except urllib.error.HTTPError as e: sys.exit(f"HTTP {e.code} {path}: {e.read()[:500].decode('utf-8','ignore')}")

def subir(f):
    p = pathlib.Path(f); ct = mimetypes.guess_type(p.name)[0] or "image/png"
    j = api("/uploads/request-url", {"files": [{"filename": p.name, "content_type": ct}]})
    fl = (j.get("data", j).get("files"))[0]
    req = urllib.request.Request(fl["upload_url"], data=p.read_bytes(), headers=fl.get("headers") or {}, method="PUT")
    urllib.request.urlopen(req, timeout=180).read()
    return fl["asset_url"]

urls = [subir(r) for r in a.refs.split(",") if r]
path = f"/video/seedance-2-5-pro-{a.res}"
body = {"prompt": pathlib.Path(a.prompt_archivo).read_text(encoding="utf-8"), "reference_images": urls, "duration": a.duracion, "aspect_ratio": a.ar,
        "camera_fixed": False, "seed": -1, "sound_effects": True, "no_music": True, "output_format": "mp4"}
j = api(path, body); tid = (j.get("data") or j).get("task_id")
if not tid: sys.exit("sin task_id: " + json.dumps(j)[:400])
print("task", tid, flush=True)
t0 = time.time()
while True:
    time.sleep(10)
    d = api(f"{path}/{tid}").get("data") or {}
    st = str(d.get("status", ""))
    if "COMPLETED" in st.upper():
        out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(urllib.request.urlopen(d["generated"][0], timeout=300).read())
        print(f"OK -> {out} ({int(time.time() - t0)} s)"); break
    if "FAILED" in st.upper() or "ERROR" in st.upper(): sys.exit("FALLO " + json.dumps(d)[:400])
    if time.time() - t0 > 1500: sys.exit("timeout " + tid)
