"""Comparativa side by side PLANO A PLANO de un clon IA Drama: referencia (izquierda, su tramo exacto) | nuestra toma (derecha, entera).
uso (desde la raiz del repo): python herramientas/comparativa/comparar_planos.py V561 [--tomas=TOMAS_APROBADAS] [--solo=P001-P020] [--prefijo=V561_] [--solo360 [--incluir=P134A,P134B]] [--reanudar] [--panel=540|720|1080] [--out=COMPARATIVA]
No usa DTW: la pareja es conocida (el MAPA_FINAL da el tramo de la referencia de cada plano). Cada clip: 1080x1020 a 25 fps (cada lado 540x960 + cabecera de 60 px),
cabecera "Vxx  Pnnn  REF x.xxs  NUESTRA y.yys  xR"; el lado mas corto congela su ultimo frame hasta igualar. Nuestra toma suena en el lado derecho (la referencia va muda para no pisarla).
Salida en trabajo/videos/<V>/COMPARATIVA/: clips/<plano>.mp4, <V>_comparacion.mp4 (todos unidos), <V>_manifest.json, list.txt. Local con ffmpeg, sin pod."""
import json
import re
import subprocess
import sys
from pathlib import Path

V = sys.argv[1]
op = lambda n, d: next((a.split("=", 1)[1] for a in sys.argv if a.startswith(n + "=")), d)
TOMAS = op("--tomas", "TOMAS_APROBADAS")
PREF = op("--prefijo", V + "_")
R = Path("trabajo/videos") / V
OUT = R / op("--out", "COMPARATIVA")
PW = int(op("--panel", 540)); PH = PW * 16 // 9
SOLO360 = "--solo360" in sys.argv
INCLUIR = op("--incluir", "").split(",")
REANUDAR = "--reanudar" in sys.argv
(OUT / "clips").mkdir(parents=True, exist_ok=True)
REF = R / "REFERENCIA" / f"{V}_Reference.mp4"
mapa = json.load(open(R / "MAPA_FINAL" / f"MAPA_FINAL_{V}.json", encoding="utf-8"))
orden = [p["plano"] for p in mapa]
FONT = "C\\:/Windows/Fonts/arial.ttf"


def seg(tc, fps=24):
    h, m, s, f = map(int, tc.split(":"))
    return h * 3600 + m * 60 + s + f / fps


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).decode())


sel = orden
if op("--solo", ""):
    a, b = op("--solo", "").split("-") if "-" in op("--solo", "") else (op("--solo", ""),) * 2
    sel = orden[orden.index(a):orden.index(b) + 1]

manifest = []
for i, p in enumerate(mapa, 1):
    pl = p["plano"]
    if pl not in sel:
        continue
    t0, t1 = seg(p["inicio"]), seg(p["fin"])
    dr = max(0.2, t1 - t0)
    f = R / TOMAS / f"{PREF}{pl}.mp4"
    if not f.exists():
        f = R / TOMAS / f"{pl}.mp4"
    if SOLO360 and pl not in INCLUIR and int(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width", "-of", "csv=p=0", str(f)]).decode().strip()) != 360:
        continue
    do = dur(f)
    d = max(dr, do)
    head = f"{V}  {pl}  clip {i}/{len(mapa)}   REF {dr:.2f}s   NUESTRA {do:.2f}s   x{do / dr:.2f}"
    th = OUT / "clips" / f"_{pl}_head.txt"
    th.write_text(head, encoding="utf-8")
    out = OUT / "clips" / f"{pl}.mp4"
    if REANUDAR and out.exists():
        manifest.append({"plano": pl, "ref_s": round(dr, 2), "nuestra_s": round(do, 2), "ratio": round(do / dr, 2), "ref_ini": round(t0, 2)})
        continue
    fc = (f"[0:v]trim=start={t0:.3f}:end={t1:.3f},setpts=PTS-STARTPTS,fps=25,scale={PW}:{PH},tpad=stop_mode=clone:stop_duration={d:.3f},trim=duration={d:.3f}[l];"
          f"[1:v]fps=25,scale={PW}:{PH},tpad=stop_mode=clone:stop_duration={d:.3f},trim=duration={d:.3f}[r];"
          f"[l][r]hstack,pad={2*PW}:{PH+60}:0:60:black,"
          f"drawtext=fontfile='{FONT}':textfile='{th.as_posix().replace(':', chr(92) + ':')}':fontcolor=white:fontsize=26:x=16:y=16,"
          f"drawtext=fontfile='{FONT}':text='REFERENCIA':fontcolor=white:fontsize=22:x=12:y={PH+60}-34:box=1:boxcolor=black@0.5,"
          f"drawtext=fontfile='{FONT}':text='NUESTRA':fontcolor=white:fontsize=22:x={PW+12}:y={PH+60}-34:box=1:boxcolor=black@0.5[v];"
          f"[1:a]aresample=44100,apad=whole_dur={d:.3f},atrim=duration={d:.3f}[a]")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(REF), "-i", str(f), "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "25", "-c:a", "aac", "-b:a", "128k", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print("FALLO", pl, r.stderr[-300:], flush=True)
        continue
    th.unlink(missing_ok=True)
    manifest.append({"plano": pl, "ref_s": round(dr, 2), "nuestra_s": round(do, 2), "ratio": round(do / dr, 2), "ref_ini": round(t0, 2)})
    print("OK", pl, flush=True)

json.dump(manifest, open(OUT / f"{V}_manifest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
(OUT / "list.txt").write_text("".join(f"file 'clips/{m['plano']}.mp4'\n" for m in manifest), encoding="utf-8")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(OUT / "list.txt"), "-c", "copy", str(OUT / f"{V}_comparacion.mp4")])
print("FIN", len(manifest), "clips")
