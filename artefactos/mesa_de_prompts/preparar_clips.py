r"""Mesa de prompts - prepara, por cada corte del original, lo que necesita la fase de tomas de video:
  CLIPS/orig/T<nn>.mp4      el corte exacto del original (con su audio; H.264 casi sin perdida)
  CLIPS/tira/T<nn>.jpg      tira de 6 fotogramas del corte (para que Claude y Anton lo lean de un vistazo)
  STILLS/finales/T<nn>.png  ultimo fotograma del corte (punto de partida si hace falta un frame final)

Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json y REF/<video>.mp4):
    python <repo>\herramientas\artefactos\mesa_de_prompts\preparar_clips.py --video REF\V565_Reference.mp4 [--solo 67 68]
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import json
import pathlib
import subprocess

ap = argparse.ArgumentParser()
ap.add_argument("--video", required=True)
ap.add_argument("--cortes", default="cortes_premiere.json")
ap.add_argument("--solo", nargs="*", type=int)
ap.add_argument("--union", nargs="+", type=int, help="cortes falsos que son un solo plano, p. ej. --union 44 45 -> CLIPS/orig/T44_45.mp4")
a = ap.parse_args()

c = json.load(open(a.cortes, encoding="utf-8"))
INI = c["inicios"]
FIN = INI[1:] + [c["fin"]]
for d in ("CLIPS/orig", "CLIPS/tira", "STILLS/finales"):
    pathlib.Path(d).mkdir(parents=True, exist_ok=True)


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, args)], check=True)


if a.union:   # cortes falsos del original: un solo clip T<a>_<b> con el rango de todos ellos
    f0, f1 = a.union[0], a.union[-1]
    ini, fin = INI[f0 - 1], FIN[f1 - 1]
    dur = fin - ini
    t = f"T{f0:02d}_{f1:02d}"
    ff("-ss", f"{ini:.3f}", "-i", a.video, "-t", f"{dur:.3f}", "-c:v", "libx264", "-crf", "14", "-preset", "veryfast",
       "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", f"CLIPS/orig/{t}.mp4")
    ff("-i", f"CLIPS/orig/{t}.mp4", "-vf", f"fps=6/{max(dur, 0.5):.3f},scale=240:-2,tile=6x1", "-frames:v", "1", "-q:v", "3", f"CLIPS/tira/{t}.jpg")
    ff("-ss", f"{max(fin - 0.06, ini):.3f}", "-i", a.video, "-frames:v", "1", f"STILLS/finales/{t}.png")
    print(t, f"{dur:.1f} s")
    raise SystemExit(0)
for n in (a.solo or range(1, len(INI) + 1)):
    ini, fin = INI[n - 1], FIN[n - 1]
    dur = fin - ini
    t = f"T{n:02d}"
    ff("-ss", f"{ini:.3f}", "-i", a.video, "-t", f"{dur:.3f}", "-c:v", "libx264", "-crf", "14", "-preset", "veryfast",
       "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", f"CLIPS/orig/{t}.mp4")
    # tira de 6 fotogramas repartidos por el corte (fps = 6 / duracion)
    ff("-i", f"CLIPS/orig/{t}.mp4", "-vf", f"fps=6/{max(dur, 0.5):.3f},scale=240:-2,tile=6x1", "-frames:v", "1", "-q:v", "3",
       f"CLIPS/tira/{t}.jpg")
    ff("-ss", f"{max(fin - 0.06, ini):.3f}", "-i", a.video, "-frames:v", "1", f"STILLS/finales/{t}.png")
    print(t, f"{dur:.1f} s")
