"""Genera una pista de SFX con ElevenLabs Sound Generation a partir de una lista (JSON de Gemini: [{t,dur,sfx,screen}] con t='mm:ss.s' del vídeo ORIGINAL)
y la coloca en la linea de tiempo del vídeo nuevo: tiempo escalado por duracion_nueva/duracion_original y encajado al corte mas cercano (si esta a <=0,6 s).
Uso (desde la raiz del repo): python herramientas/audio/sfx_desde_lista.py lista.json --salida carpeta --orig 93.5 --nuevo 86.52 --cortes cortes.json [--saltar 3,7] [--solo-lista]
Salida: carpeta/sfx_##_<t>.mp3 por efecto, carpeta/sfx_mezcla.wav (todo colocado) y carpeta/sfx_tiempos.txt. La clave ELEVENLABS_API_KEY se lee del entorno o de .env."""
import argparse, json, os, pathlib, subprocess, urllib.request
ap = argparse.ArgumentParser(); ap.add_argument("lista"); ap.add_argument("--salida", required=True)
ap.add_argument("--orig", type=float, required=True); ap.add_argument("--nuevo", type=float, required=True)
ap.add_argument("--cortes"); ap.add_argument("--saltar", default=""); ap.add_argument("--prompts", help="json {indice: prompt en ingles} para sustituir la descripcion")
ap.add_argument("--influence", type=float, default=0.6); a = ap.parse_args()
K = os.environ.get("ELEVENLABS_API_KEY", "")   # el entorno manda; .env solo si no hay variable
if not K and pathlib.Path(".env").exists():
    for l in pathlib.Path(".env").read_text(encoding="utf-8").splitlines():
        if l.startswith("ELEVENLABS_API_KEY="): K = l.split("=", 1)[1].strip().strip('"\'')
out = pathlib.Path(a.salida); out.mkdir(parents=True, exist_ok=True)
lst = json.load(open(a.lista, encoding="utf-8")); pr = json.load(open(a.prompts, encoding="utf-8")) if a.prompts else {}
cortes = json.load(open(a.cortes)) if a.cortes else []
saltar = {int(x) for x in a.saltar.split(",") if x}
sec = lambda s: int(s.split(":")[0]) * 60 + float(s.split(":")[1])
esc = a.nuevo / a.orig; filas = []
for i, e in enumerate(lst):
    if i in saltar: continue
    t = sec(e["t"]) * esc
    if cortes:
        c = min(cortes, key=lambda x: abs(x - t))
        if abs(c - t) <= 0.6: t = c
    d = max(0.6, min(float(e.get("dur", 2)), 5))
    f = out / f"sfx_{i:02d}_{t:05.1f}s.mp3"
    if not f.exists():
        req = urllib.request.Request("https://api.elevenlabs.io/v1/sound-generation", method="POST",
            data=json.dumps({"text": pr.get(str(i), e["sfx"]), "duration_seconds": d, "prompt_influence": a.influence}).encode(),
            headers={"xi-api-key": K, "Content-Type": "application/json"})
        f.write_bytes(urllib.request.urlopen(req, timeout=180).read())
    filas.append((i, t, d, f, e["sfx"]))
    print("ok", f.name, flush=True)
(out / "sfx_tiempos.txt").write_text("\n".join(f"{i:02d}  {t:6.2f}s  {d:.1f}s  {f.name}  {s}" for i, t, d, f, s in filas), encoding="utf-8")
cmd = ["ffmpeg", "-v", "error", "-y"]
for _, _, _, f, _ in filas: cmd += ["-i", str(f)]
flt = "".join(f"[{k}:a]adelay={int(t*1000)}|{int(t*1000)},volume=0.9[a{k}];" for k, (_, t, _, _, _) in enumerate(filas))
flt += "".join(f"[a{k}]" for k in range(len(filas))) + f"amix=inputs={len(filas)}:normalize=0,atrim=0:{a.nuevo},apad=whole_dur={a.nuevo}[o]"
cmd += ["-filter_complex", flt, "-map", "[o]", "-ar", "44100", "-ac", "2", str(out / "sfx_mezcla.wav")]
subprocess.run(cmd, check=True); print("mezcla ->", out / "sfx_mezcla.wav")
