r"""Recodifica los clips de una carpeta (p. ej. APROBADOS_1080) a un mp4 comodo para EDITAR en Premiere: GOP corto (un fotograma clave cada 12) y tope de bitrate (por defecto 20 Mb/s).
Motivo (V565, 30 nov 2026): los clips escalados salian con UN solo fotograma clave por clip y 60-115 Mb/s; Premiere decodificaba desde el segundo 0 en cada corte y la reproduccion iba a tirones aunque el PC estuviera libre.

Uso (desde la raiz del repo):
  python herramientas/video/recodificar_edicion.py <carpeta> [--mbps 20] [--gop 12] [--hilos 3] [--sin-guardar]
  <carpeta> = p. ej. trabajo/videos/V565/APROBADOS_1080

Que hace con cada .mp4 de la carpeta (no entra en subcarpetas):
  - codifica a <nombre>.tmp.mp4 con x264 (crf 14, tope --mbps, GOP --gop, audio copiado, mismo tamano, mismos fps, mismos fotogramas);
  - comprueba que quedan los mismos fotogramas y la misma duracion (+-1 fotograma) y que hay fotogramas clave cada --gop;
  - mueve el original a <carpeta>_ORIG (no se borra nunca; con --sin-guardar el original se queda donde esta y el nuevo va a <carpeta>_EDIT) y deja el nuevo con el MISMO nombre,
    para que los proyectos de Premiere que apuntan a la ruta no se enteren.
  - se salta los clips que ya cumplen (mas de un fotograma clave cada --gop*2 s y bitrate <= --mbps*1,25).
Es idempotente: se puede relanzar. Cierra Premiere antes (si no, los ficheros estan bloqueados). Coste: solo CPU, 0 $.
Mejora pendiente para la mesa: llamarlo desde aprobados.py al escalar (ver memoria mesa-pendiente-codificar-aprobados-edicion)."""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ap = argparse.ArgumentParser()
ap.add_argument("carpeta")
ap.add_argument("--mbps", type=float, default=20.0)
ap.add_argument("--gop", type=int, default=12)
ap.add_argument("--hilos", type=int, default=3)
ap.add_argument("--sin-guardar", action="store_true", help="no mueve el original: deja los nuevos en <carpeta>_EDIT")
a = ap.parse_args()
CARP = pathlib.Path(a.carpeta).resolve()
ORIG = CARP.with_name(CARP.name + "_ORIG")
EDIT = CARP.with_name(CARP.name + "_EDIT")


def sonda(f):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                                   "stream=nb_read_packets,r_frame_rate,width,height:format=duration,bit_rate", "-of", "json", str(f)],
                                  capture_output=True, text=True).stdout)
    s = j["streams"][0]
    fl = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=flags", "-of", "csv=p=0", str(f)],
                        capture_output=True, text=True).stdout.split()
    claves = sum(1 for x in fl if x.startswith("K"))
    return {"frames": int(s["nb_read_packets"]), "dur": float(j["format"]["duration"]), "mbps": int(j["format"].get("bit_rate", 0)) / 1e6,
            "claves": claves, "wh": (s["width"], s["height"]), "fps": s["r_frame_rate"]}


def hacer(f):
    o = sonda(f)
    if o["claves"] * a.gop * 2 >= o["frames"] and o["mbps"] <= a.mbps * 1.25:
        return f.name, "ya cumple", o["mbps"], o["claves"]
    tmp = f.with_name(f.stem + ".tmp.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(f), "-map", "0:v:0", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium", "-crf", "14",
           "-maxrate", f"{a.mbps}M", "-bufsize", f"{a.mbps * 2}M", "-g", str(a.gop), "-keyint_min", str(a.gop), "-sc_threshold", "0", "-bf", "2",
           "-pix_fmt", "yuv420p", "-fps_mode", "passthrough", "-c:a", "copy", "-movflags", "+faststart", str(tmp)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not tmp.exists():
        tmp.unlink(missing_ok=True)
        return f.name, "ERROR ffmpeg: " + r.stderr[-200:], 0, 0
    n = sonda(tmp)
    if n["frames"] != o["frames"] or abs(n["dur"] - o["dur"]) > 1 / 24 or n["wh"] != o["wh"] or n["claves"] < 2 and o["frames"] > a.gop * 2:
        tmp.unlink(missing_ok=True)
        return f.name, f"NO VALE (frames {o['frames']}->{n['frames']}, dur {o['dur']:.2f}->{n['dur']:.2f}, claves {n['claves']}): se deja el original", n["mbps"], n["claves"]
    if a.sin_guardar:
        EDIT.mkdir(exist_ok=True)
        shutil.move(str(tmp), str(EDIT / f.name))
    else:
        ORIG.mkdir(exist_ok=True)
        shutil.move(str(f), str(ORIG / f.name))
        shutil.move(str(tmp), str(f))
    return f.name, "ok", n["mbps"], n["claves"]


clips = sorted(p for p in CARP.glob("*.mp4") if not p.name.endswith(".tmp.mp4"))
for t in CARP.glob("*.tmp.mp4"):
    t.unlink()
print(f"{len(clips)} clips en {CARP}")
malos = 0
with ThreadPoolExecutor(max_workers=a.hilos) as ex:
    for nombre, est, mb, k in ex.map(hacer, clips):
        print(f"{nombre}: {est}" + (f" ({mb:.1f} Mb/s, {k} claves)" if est == "ok" else ""), flush=True)
        malos += est.startswith(("ERROR", "NO VALE"))
print("TERMINADO" + (f" con {malos} sin recodificar" if malos else " sin fallos"))
sys.exit(1 if malos else 0)
