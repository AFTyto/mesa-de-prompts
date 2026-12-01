"""VO con ElevenLabs (Text to Dialogue, eleven_v4): version Python de .claude/skills/voiceover-elevenlabs/scripts/vo_dialogue.mjs (para PCs sin node).
Mismo metodo: un segmento por frase (. ! ?), mismo voice_id, intro de prueba mexicana al principio, [pause] tras cada frase, settings 0.5/0.75, seed 12345, mp3_44100_128.
uso (desde la raiz del repo): python herramientas/voz/vo_dialogue.py --voz <alias|voice_id> --in guion.txt --out ruta/V654_VO_MEX.mp3 [--dry] [--sin-intro] [--lang es]
La clave ELEVENLABS_API_KEY se lee del entorno o de .env en el momento de usarla; nunca se imprime. Voces: .claude/skills/voiceover-elevenlabs/voices.json (la voz la elige siempre el usuario)."""
import argparse, json, os, re, sys, urllib.request, urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INTRO = "No manches wey, la neta?, prueba de voz mexicana."
ap = argparse.ArgumentParser()
ap.add_argument("--voz", required=True); ap.add_argument("--in", dest="inp", required=True); ap.add_argument("--out")
ap.add_argument("--dry", action="store_true"); ap.add_argument("--sin-intro", action="store_true"); ap.add_argument("--lang")
ap.add_argument("--seed", type=int, default=12345); ap.add_argument("--stability", type=float, default=0.5); ap.add_argument("--similarity", type=float, default=0.75)
a = ap.parse_args()

reg = json.loads((ROOT / ".claude/skills/voiceover-elevenlabs/voices.json").read_text(encoding="utf-8-sig"))["voces"]
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
voz = None
if re.fullmatch(r"[A-Za-z0-9]{20}", a.voz):
    voz = {"voice_id": a.voz, "nombre": a.voz}
else:
    for k, v in reg.items():
        if norm(a.voz) in {norm(k), norm(v.get("nombre", ""))} | {norm(x) for x in v.get("alias", [])}:
            voz = v; break
if not voz:
    sys.exit("No se resolvio la voz: pasa un alias de voices.json o un voice_id.")

txt = Path(a.inp).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
txt = re.sub(r"\[[^\]]*\]", "", txt)
frases = [re.sub(r"\s+", " ", f).strip() for f in re.findall(r"[^.!?]+[.!?]+|[^.!?]+$", txt) if f.strip()]
inputs = ([] if a.sin_intro else [{"text": INTRO, "voice_id": voz["voice_id"]}]) + [{"text": f + " [pause]" if re.search(r"[.!?]$", f) else f, "voice_id": voz["voice_id"]} for f in frases]
print(f"voz: {voz.get('nombre')} ({voz['voice_id']}) | eleven_v4 | seed {a.seed} | segmentos {len(inputs)}")
for i, s in enumerate(inputs, 1): print(f"{i:2}. {s['text']}")
out = Path(a.out) if a.out else ROOT / "_salidas" / "vo_dialogue.mp3"
if a.dry:
    print("DRY: sin llamada a la API (0 creditos)."); sys.exit(0)
key = os.environ.get("ELEVENLABS_API_KEY") or next((l.split("=", 1)[1].strip().strip(chr(34)+chr(39)) for l in (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines() if l.startswith("ELEVENLABS_API_KEY=")), None)
if not key: sys.exit("Falta ELEVENLABS_API_KEY en .env")
body = {"inputs": inputs, "model_id": "eleven_v4", "settings": {"stability": a.stability, "similarity": a.similarity}, "seed": a.seed}
if a.lang: body["language_code"] = a.lang
req = urllib.request.Request("https://api.elevenlabs.io/v1/text-to-dialogue?output_format=mp3_44100_128", data=json.dumps(body).encode(),
                             headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
try:
    audio = urllib.request.urlopen(req, timeout=300).read()
except urllib.error.HTTPError as e:
    sys.exit(f"HTTP {e.code}: {e.read()[:600].decode('utf-8', 'ignore')}")
out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(audio)
out.with_suffix(".inputs.json").write_text(json.dumps({"voz": voz.get("nombre"), "voice_id": voz["voice_id"], "seed": a.seed, "inputs": inputs}, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"OK -> {out} ({len(audio)//1024} KB)")
