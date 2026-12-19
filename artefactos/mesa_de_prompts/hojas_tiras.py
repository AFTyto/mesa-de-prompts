r"""Mesa de prompts - HOJAS DE TIRAS: agrupa las tiras ya hechas (CLIPS/tira/T<nn>.jpg) en hojas de
contacto para leer varios planos de un vistazo, SIN Pillow (solo ffmpeg). Sale una hoja por tanda de
planos, con los planos en el orden de los cortes.

Uso (desde trabajo/videos/<Vxx>/, con CLIPS/tira/ de preparar_clips.py):
    python <repo>\herramientas\artefactos\mesa_de_prompts\hojas_cortes.py                # todas las tiras, 5 por hoja
    python ...\hojas_cortes.py [--de 1 --hasta 17] [--por-hoja 4] [--ancho 360] [--out CLIPS/mapa/hojas]
Para leerlas: abrir los jpg (o mostrarlos al director). No re-mide los cortes: usa lo que hay en disco.
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import pathlib
import re
import subprocess

ap = argparse.ArgumentParser()
ap.add_argument("--tiras", default="CLIPS/tira")
ap.add_argument("--de", type=int, default=1)
ap.add_argument("--hasta", type=int, default=999)
ap.add_argument("--por-hoja", type=int, default=5)
ap.add_argument("--ancho", type=int, default=360, help="ancho de cada tira en la hoja (una tira = 6 fotogramas)")
ap.add_argument("--out", default="CLIPS/mapa/hojas")
a = ap.parse_args()
PROY = pathlib.Path(".").resolve()


def main():
    src = PROY / a.tiras
    tiras = sorted((int(re.sub(r"\D", "", p.stem)), p) for p in src.glob("T*.jpg"))
    tiras = [(n, p) for n, p in tiras if a.de <= n <= a.hasta]
    if not tiras:
        raise SystemExit(f"no hay tiras en {src} (primero: preparar_clips.py --video REF/...mp4)")
    out = PROY / a.out
    out.mkdir(parents=True, exist_ok=True)
    hechas = []
    for k in range(0, len(tiras), a.por_hoja):
        lote = tiras[k:k + a.por_hoja]
        nums = [n for n, _ in lote]
        dst = out / f"hoja_{nums[0]:02d}-{nums[-1]:02d}.jpg"
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
        for _, p in lote:
            cmd += ["-i", str(p)]
        if len(lote) == 1:
            fc = f"[0:v]scale={a.ancho}:-2:flags=lanczos"
        else:
            fc = ";".join(f"[{i}:v]scale={a.ancho}:-2:flags=lanczos[s{i}]" for i in range(len(lote)))
            fc += ";" + "".join(f"[s{i}]" for i in range(len(lote))) + f"vstack=inputs={len(lote)}"
        cmd += ["-filter_complex", fc, "-frames:v", "1", "-update", "1", "-q:v", "3", str(dst)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            print("ffmpeg:", (r.stderr or r.stdout)[-300:])
            continue
        hechas.append((dst, nums))
        print(f"{dst.name}: T{nums[0]:02d}-T{nums[-1]:02d} ({len(dst.read_bytes())/1024:.0f} KB)")
    print(f"\n{len(hechas)} hojas en {a.out}. Cada fila = un plano, con sus 6 fotogramas de izquierda a derecha.")


if __name__ == "__main__":
    main()
