"""Rehace UNA vez cada toma indicada en un JSON de correcciones (events, emotion, gaze, dur, hablante, camera, ref opcional) y deja la nueva como TOMAS/<plano>.mp4 (la anterior pasa a <plano>_v<n>.mp4).
uso (desde la raiz del repo): python rehacer_lote.py V561 <correcciones.json> [--res=360p] [--solo P013,P017] [--res-plano P084=1080p,P085=1080p] [--solo-res P084,P085]
  --solo-res = rehace esas tomas SIN cambiar el prompt (por ejemplo a 1080p). Una toma por vez, sin reintentos; para al primer 429/cuota; los bloqueos por politica se anotan y sigue.
  Registro en TOMAS/log_correcciones.txt."""
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

V = sys.argv[1]
CORR = json.load(open(sys.argv[2], encoding="utf-8"))
arg = lambda k, d=None: next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith(k + "=")), d)
RES = arg("--res", "360p")
SOLO = arg("--solo")
SOLO_RES = arg("--solo-res")
RES_PLANO = dict(x.split("=") for x in arg("--res-plano", "").split(",") if x)
T = Path("trabajo/videos") / V / "TOMAS"
RUN = Path(".claude/skills/drama-ad-machine/scripts/gemini_run.py")
LOG = T / "log_correcciones.txt"
ACENTO = "speaking Spanish with a clear Latin American accent."
VOZ = {
    "MARI": "The woman has a soft, light, slightly breathy voice, a woman in her late forties " + ACENTO,
    "RAFA": "The man has a warm, friendly baritone voice, a man in his late forties " + ACENTO,
    "LETY": "The woman in the green top has a bright, firm, energetic voice, a woman in her late forties " + ACENTO,
    "XIMENA": "The woman in the orange hoodie has a lively, slightly teasing adult voice, a woman in her twenties " + ACENTO,
    "ROSY": "The woman with glasses has a brisk, slightly raspy voice, a woman in her fifties " + ACENTO,
    "FOTOGRAFO": "The man has a cheerful, resonant voice, a man in his late fifties " + ACENTO,
    "MARI_MX": "The woman has a soft, light, slightly breathy voice, a woman in her late forties speaking Spanish with a clear Mexico City accent.",
    "COMPANERA": "The woman has a smooth, calm voice, a woman in her late forties " + ACENTO,
}


def anota(s):
    print(s, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(time.strftime("%H:%M:%S ") + s + "\n")


def lanza(i, texto, job, res, dur=None):
    job = dict(job)
    job.update(prompt=texto, resolution=res, out=str(T / f"{i}_nueva.mp4").replace("\\", "/"))
    if dur:
        job["duration"] = dur
    tmp = T / f"_job_{i}_nueva.json"
    json.dump({"jobs": [job]}, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    r = subprocess.run([sys.executable, str(RUN), "--jobs", str(tmp), "--concurrency", "1"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    tmp.unlink(missing_ok=True)
    nueva = T / f"{i}_nueva.mp4"
    out = (r.stdout or "") + (r.stderr or "")
    if nueva.exists():
        n = 1
        while (T / f"{i}_v{n}.mp4").exists():
            n += 1
        if (T / f"{i}.mp4").exists():
            shutil.move(T / f"{i}.mp4", T / f"{i}_v{n}.mp4")
        shutil.move(nueva, T / f"{i}.mp4")
        return "OK", f"{i} OK {job['duration']} s {res} (anterior: {i}_v{n}.mp4)"
    if re.search(r"429|quota|RESOURCE_EXHAUSTED|billing|outstanding balance", out, re.I) and not re.search(r"moderation|safety|policy", out, re.I):
        return "CUOTA", f"{i} PARADA cuota/facturacion: {out.strip()[-250:]}"
    if re.search(r"moderation|safety|policy|blocked|sensitive", out, re.I):
        return "POLITICA", f"{i} BLOQUEADA por politica de seguridad"
    return "FALLO", f"{i} FALLO: {out.strip()[-250:]}"


planos = sorted(set(list(CORR) + (SOLO_RES.split(",") if SOLO_RES else [])), key=lambda x: (int(re.match(r"P(\d+)", x).group(1)), x))
if SOLO:
    planos = [p for p in planos if p in SOLO.split(",")]
for i in planos:
    job = json.load(open(T / f"jobs_{i}.json", encoding="utf-8"))["jobs"][0]
    res = RES_PLANO.get(i, RES)
    if SOLO_RES and i in SOLO_RES.split(",") and i not in CORR:
        estado, msg = lanza(i, job["prompt"], job, res)
    else:
        c = CORR[i]
        t = (T / "prompts" / f"{i}.txt").read_text(encoding="utf-8")
        dur = c.get("dur") or job["duration"]
        t = re.sub(r"Duration: \d+ seconds\.", f"Duration: {dur} seconds.", t, count=1)
        if c.get("camera"):
            t = re.sub(r"Single continuous shot, .*?\n", "Single continuous shot, " + c["camera"] + ". No other cuts.\n", t, count=1)
        t = re.sub(r"Event script:\n.*?\n\nEmotion:", lambda m: "Event script:\n" + c["events"] + "\n\nEmotion:", t, count=1, flags=re.S)
        t = re.sub(r"Emotion: .*?\n\nVoices:", lambda m: "Emotion: " + c["emotion"] + "\n\nVoices:", t, count=1, flags=re.S)
        t = re.sub(r"Consistency: .*", lambda m: "Consistency: " + c["gaze"] + ". Faces, clothing and the room stay exactly as in the first frame.", t, count=1, flags=re.S)
        voz = c.get("voz") or ((VOZ[c["hablante"]] + " This is the only speaker.") if c.get("hablante") else "Nobody speaks.")
        t = re.sub(r"Voices: .*?\n\nSound:", lambda m: "Voices: " + voz + "\n\nSound:", t, count=1, flags=re.S)
        (T / "prompts" / f"{i}_corr.txt").write_text(t, encoding="utf-8")
        if c.get("refs"):
            job["refs"] = c["refs"]  # varias referencias: la primera es el primer fotograma (p. ej. + foto del paquete)
            t = t.replace("the attached image is the exact first frame.", "the first attached image is the exact first frame; the second attached image is the exact design of the pouch.")
        elif c.get("ref"):
            job["refs"] = [c["ref"]]
        estado, msg = lanza(i, t, job, res, dur)
    anota(msg)
    if estado == "CUOTA":
        break
anota("FIN del lote")
