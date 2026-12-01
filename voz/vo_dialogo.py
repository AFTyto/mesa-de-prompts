r"""VO con ElevenLabs Text to Dialogue (eleven_v4): un segmento por frase, misma voz, intro de prueba mexicana primero.
Prueba varias voces con las mismas frases para elegir.

Uso (desde cualquier carpeta; las rutas de salida son las que se pasen):
    python herramientas\voz\vo_dialogo.py --frases hook1.txt --voces "pamela=pmruOMcxgUotq2bYO5Ne,melissa=kjHz50TasdqbpbfK4uaN" \
        --salida trabajo\videos\V650\VO --prefijo V650_VO_MEX_hook1 [--acting "[excited, fast-paced]"] [--dry] [--sin-intro]
`--frases`: un .txt UTF-8 con una frase por linea. Escribe <prefijo>_<alias>.mp3 y .inputs.json (lo enviado).
La clave se lee de la variable de entorno ELEVENLABS_API_KEY (o de .env en la raiz del repo); nunca se imprime.
La linea de prueba (intro) no va en el video: se recorta del audio final.
"""
import argparse
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--frases", required=True)
ap.add_argument("--voces", required=True, help="alias=voice_id separados por coma")
ap.add_argument("--salida", required=True)
ap.add_argument("--prefijo", required=True)
ap.add_argument("--acting", default="")
ap.add_argument("--stability", type=float, default=0.5)
ap.add_argument("--similarity", type=float, default=0.75)
ap.add_argument("--seed", type=int, default=12345)
ap.add_argument("--sin-intro", action="store_true")
ap.add_argument("--dry", action="store_true")
a = ap.parse_args()

KEY = os.environ.get("ELEVENLABS_API_KEY", "")
if not KEY:
    aqui = pathlib.Path(__file__).resolve()
    envf = next((p / ".env" for p in aqui.parents if (p / ".env").exists()), None)
    if envf:
        for l in envf.read_text(encoding="utf-8").splitlines():
            if l.startswith("ELEVENLABS_API_KEY="):
                KEY = l.split("=", 1)[1].strip().strip('"').strip("'")
if not KEY and not a.dry:
    sys.exit("Falta ELEVENLABS_API_KEY")

INTRO = "No manches wey, la neta?, prueba de voz mexicana."
frases = [l.strip() for l in pathlib.Path(a.frases).read_text(encoding="utf-8-sig").splitlines() if l.strip()]
out = pathlib.Path(a.salida)
out.mkdir(parents=True, exist_ok=True)
for par in a.voces.split(","):
    alias, vid = par.split("=")
    inputs = [] if a.sin_intro else [{"text": INTRO, "voice_id": vid}]
    inputs += [{"text": f"{a.acting} {f} [pause]".strip(), "voice_id": vid} for f in frases]
    payload = {"inputs": inputs, "model_id": "eleven_v4", "settings": {"stability": a.stability, "similarity_boost": a.similarity} if False else
               {"stability": a.stability, "similarity": a.similarity}, "seed": a.seed, "language_code": "es"}
    base = out / f"{a.prefijo}_{alias}"
    base.with_suffix(".inputs.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if a.dry:
        print(alias, "DRY", len(inputs), "segmentos")
        continue
    req = urllib.request.Request("https://api.elevenlabs.io/v1/text-to-dialogue?output_format=mp3_44100_128",
                                 data=json.dumps(payload).encode("utf-8"),
                                 headers={"xi-api-key": KEY, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    try:
        audio = urllib.request.urlopen(req, timeout=180).read()
    except urllib.error.HTTPError as e:
        print(alias, "HTTP", e.code, e.read()[:400])
        continue
    base.with_suffix(".mp3").write_bytes(audio)
    print("OK", base.with_suffix(".mp3"), len(audio) // 1024, "KB")
