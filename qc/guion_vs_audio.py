"""Comprueba que cada linea del guion aprobado aparece en la transcripcion del audio de un export.
uso (desde la raiz del repo): python herramientas/qc/guion_vs_audio.py <config.json>
config.json: {"video": "<export.mp4>", "guion": "<GUION.txt>", "out": "<carpeta salida>", "desde_linea": 33}
- Extrae el audio con ffmpeg, lo transcribe con ElevenLabs scribe_v1 (es, palabras con tiempo; clave en la
  variable de entorno ELEVENLABS_API_KEY, nunca se imprime) y compara cada linea hablada del guion (RAFA:, MARI (voz en off):...)
  contra la mejor ventana de palabras de la transcripcion.
- Salida: <out>/transcripcion_audio.json y <out>/guion_vs_audio.txt (OK / PARCIAL / FALTA por linea, con lo oido y el minuto)."""
import difflib
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import requests

cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
out = Path(cfg["out"])
out.mkdir(parents=True, exist_ok=True)
tjson = out / "transcripcion_audio.json"

if not tjson.exists():
    mp3 = out / "audio_export.mp3"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", cfg["video"], "-vn", "-ac", "1", "-ar", "22050", "-b:a", "64k", str(mp3)], check=True)
    key = os.environ.get("ELEVENLABS_API_KEY") or ""
    if not key:
        sys.exit("falta ELEVENLABS_API_KEY")
    with open(mp3, "rb") as f:
        r = requests.post("https://api.elevenlabs.io/v1/speech-to-text", headers={"xi-api-key": key},
                          data={"model_id": "scribe_v1", "language_code": "spa", "timestamps_granularity": "word", "tag_audio_events": "false"},
                          files={"file": ("a.mp3", f, "audio/mpeg")}, timeout=900)
    r.raise_for_status()
    tjson.write_text(json.dumps(r.json(), ensure_ascii=False), encoding="utf-8")

tr = json.loads(tjson.read_text(encoding="utf-8"))


def norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", s).split()


# palabras de la transcripcion con tiempo
tw = [(w["text"], w["start"]) for w in tr["words"] if w.get("type", "word") == "word"]
tn = []  # (palabra normalizada, tiempo)
for t, s in tw:
    for p in norm(t):
        tn.append((p, s))
words = [p for p, _ in tn]

lineas = Path(cfg["guion"]).read_text(encoding="utf-8-sig").splitlines()[cfg.get("desde_linea", 33) - 1:]
pat = re.compile(r"^([A-ZÁÉÍÓÚÑ ]+)(\([^)]*\))?:\s*(.+)$")
res = []
for i, l in enumerate(lineas, cfg.get("desde_linea", 33)):
    m = pat.match(l.strip())
    if not m:
        continue
    texto = m.group(3)
    g = norm(texto)
    if not g:
        continue
    n = len(g)
    best = (0.0, 0)
    for a in range(0, max(1, len(words) - n + 1)):
        for ln in (n, n + 2):
            seg = words[a:a + ln]
            sm = difflib.SequenceMatcher(None, g, seg, autojunk=False)
            cov = sum(b.size for b in sm.get_matching_blocks()) / n
            if cov > best[0]:
                best = (cov, a, ln)
    cov, a = best[0], best[1]
    ln = best[2] if len(best) > 2 else n
    oido = " ".join(words[a:a + ln])
    t = tn[a][1] if tn else 0
    est = "OK" if cov >= 0.85 else ("PARCIAL" if cov >= 0.6 else "FALTA")
    res.append((i, m.group(1).strip() + (" " + m.group(2) if m.group(2) else ""), texto, est, cov, t, oido))

with open(out / "guion_vs_audio.txt", "w", encoding="utf-8") as f:
    cuenta = {"OK": 0, "PARCIAL": 0, "FALTA": 0}
    for i, quien, texto, est, cov, t, oido in res:
        cuenta[est] += 1
        f.write(f"L{i} [{est} {cov:.0%}] {int(t // 60)}:{t % 60:04.1f} {quien}: {texto}\n")
        if est != "OK":
            f.write(f"      oido: {oido}\n")
    f.write(f"\nTOTAL {len(res)}: {cuenta}\n")
print("listo", out / "guion_vs_audio.txt")
