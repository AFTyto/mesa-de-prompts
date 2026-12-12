r"""Mesa de prompts - detecta los cortes de plano de un video y escribe cortes_premiere.json
({"inicios": [0.0, t2, ...], "fin": duracion}) + el primer fotograma de cada plano en STILLS/inicios/T<nn>.png (y .jpg).

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\detectar_cortes.py --video REF\V623_Reference.mp4 [--umbral 0.25] [--offset 0.08]
Sin dependencias (solo ffmpeg/ffprobe en el PATH). Revisa el resultado con una hoja de contactos: los cortes falsos (zoom,
movimiento fuerte) se descartan editando cortes_premiere.json.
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
import re
import subprocess

ap = argparse.ArgumentParser()
ap.add_argument("--video", required=True)
ap.add_argument("--umbral", type=float, default=0.25)
ap.add_argument("--offset", type=float, default=0.08, help="segundos tras el inicio del plano para sacar su fotograma")
ap.add_argument("--min", type=float, default=0.4, help="un plano de menos de estos segundos se funde con el vecino")
ap.add_argument("--inicios", type=float, nargs="+", help="usar estos inicios de plano (p. ej. leidos de Premiere) en vez de detectarlos")
ap.add_argument("--solo-json", action="store_true", help="no saca los fotogramas")
a = ap.parse_args()

dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.video],
                           capture_output=True, text=True, check=True).stdout.strip())
r = subprocess.run(["ffmpeg", "-v", "info", "-i", a.video, "-an", "-vf", f"select='gt(scene,{a.umbral})',showinfo", "-f", "null", "-"],
                   capture_output=True, text=True)
cortes = sorted({round(float(m), 3) for m in re.findall(r"pts_time:([0-9.]+)", r.stderr)})
inicios = [0.0] + [c for c in cortes if c > 0.2]
# descarta los "planos" de menos de --min s (parpadeos): se funden con el plano anterior (el primero con el siguiente)
fin_total = round(dur, 3)
if a.inicios:
    inicios = list(a.inicios)
cambio = not a.inicios
while cambio:
    cambio = False
    for i in range(len(inicios)):
        f = inicios[i + 1] if i + 1 < len(inicios) else fin_total
        if f - inicios[i] < a.min and len(inicios) > 1:
            del inicios[i if i > 0 else 1]
            cambio = True
            break
json.dump({"inicios": inicios, "fin": round(dur, 3)}, open("cortes_premiere.json", "w", encoding="utf-8"), indent=1)
print(len(inicios), "planos; duracion", round(dur, 2), "s ->", "cortes_premiere.json")
if not a.solo_json:
    pathlib.Path("STILLS/inicios").mkdir(parents=True, exist_ok=True)
    for viejo in pathlib.Path("STILLS/inicios").glob("T[0-9][0-9].*"):
        viejo.unlink()
    for i, t in enumerate(inicios, 1):
        for ext, extra in (("png", []), ("jpg", ["-q:v", "3"])):
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t + a.offset:.3f}", "-i", a.video, "-frames:v", "1", *extra,
                            f"STILLS/inicios/T{i:02d}.{ext}"], check=True)
    print("fotogramas en STILLS/inicios/")
for i, t in enumerate(inicios, 1):
    fin = inicios[i] if i < len(inicios) else dur
    print(f"T{i:02d}  {t:6.2f}-{fin:6.2f}  ({fin - t:.2f} s)")
