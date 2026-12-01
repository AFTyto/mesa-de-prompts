"""Genera la voz en off de una narradora como tomas de Omni: ella dice cada frase a cámara con acting y luego en edicion se usa solo el audio.
uso (desde la raiz del repo): python herramientas/omni/generar_vo_omni.py V561 <lineas.json> <primer_fotograma.png> [--res=360p] [--concurrencia=3] [--saltar=L04] [--solo=L01,L02]
lineas.json = [{"id":"L01","texto":"...","emocion_en":"quiet and tired, ...","dur":4}, ...]  (dur en s, minimo 3, maximo 15)
Salida: trabajo/videos/<V>/VOICE/VO_OMNI/<id>_omni.mp4 + jobs.json; no reitera: si el fichero existe, lo salta. Misma descripcion de voz en todas las tomas para que el timbre se parezca.
Despues, STT de cada toma contra el texto y extraer el audio con ffmpeg."""
import json
import subprocess
import sys
from pathlib import Path

V, LINEAS, FRAME = sys.argv[1], sys.argv[2], sys.argv[3]
op = lambda n, d: next((x.split("=", 1)[1] for x in sys.argv if x.startswith(n + "=")), d)
RES, CONC = op("--res", "360p"), op("--concurrencia", "3")
SALTAR = set(op("--saltar", "").split(","))
SOLO = set(x for x in op("--solo", "").split(",") if x)
OUT = Path("trabajo/videos") / V / "VOICE" / "VO_OMNI"
OUT.mkdir(parents=True, exist_ok=True)
RUN = ".claude/skills/drama-ad-machine/scripts/gemini_run.py"
VOZ = "The woman has a soft, light, slightly breathy voice, a woman in her late forties speaking Spanish with a clear Latin American accent. This is the only speaker."
PLANTILLA = """Duration: {dur} seconds.
Single continuous shot, locked-off close-up, completely static, no zoom, no push-in, no pan. No other cuts.

References: the attached image is the exact first frame. Keep its framing, lighting, colors and the look of the woman exactly as shown.

Characters: A woman in her late forties with shoulder-length wavy dark hair, freckles on an oval face, wearing a mustard-yellow scoop-neck short-sleeved t-shirt. She keeps this appearance, clothing, hair and voice throughout.

Place and anchors: She stands centered in a bright home kitchen in daylight, and no one else enters the frame.

Event script:
0-{fin} seconds: She looks at the camera and tells a memory with real feeling, {emocion}, and says calmly, in Spanish: "{texto}" with small lip movements. She finishes the last word by {fin} seconds. At the end she holds a quiet expression that fits what she just said.

Emotion: {emocion}, with expressive eyebrows and small head movements.

Voices: {voz}

Sound: Quiet ambient kitchen room tone. No music. No subtitles, no on-screen text.

Consistency: she looks toward the camera as she speaks. Face, clothing and the room stay exactly as in the first frame."""

jobs = []
for l in json.load(open(LINEAS, encoding="utf-8")):
    if l["id"] in SALTAR or (SOLO and l["id"] not in SOLO):
        continue
    dur = max(3, min(15, int(l["dur"])))
    p = PLANTILLA.format(dur=dur, fin=max(2, dur - 1), emocion=l["emocion_en"], texto=l["texto"], voz=VOZ)
    jobs.append({"key": "VO_" + l["id"], "kind": "video", "out": str(OUT / (l["id"] + "_omni.mp4")).replace("\\", "/"), "prompt": p,
                 "refs": [FRAME], "aspect_ratio": "9:16", "resolution": RES, "duration": dur})
json.dump({"jobs": jobs}, open(OUT / "jobs.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
subprocess.run([sys.executable, RUN, "--jobs", str(OUT / "jobs.json"), "--concurrency", CONC])
