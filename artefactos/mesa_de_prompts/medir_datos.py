r"""Mesa de prompts - MEDIR EL PESO DE DATOS de un proyecto de mesa (cuanta red gasta un video):
suma, por carpetas y tipos, lo que se DESCARGA de la API (clips de Omni en TAKES, imagenes), lo que se
SUBE (frames, hojas de personajes, swaps), el video de referencia y las llamadas de generacion registradas
en TAKES/_jobs. Sirve para saber cuanto consumo de internet tiene un video antes de lanzarlo (moviles, 4G).

Entrada:  la carpeta del proyecto de mesa (trabajo/videos/.../V<n>).
Salida:   informe por consola (MB por carpeta y tipo, por clip, nº de llamadas, subida estimada x1,33 por base64).
Uso (desde cualquier carpeta):  python <repo>\herramientas\artefactos\mesa_de_prompts\medir_datos.py "trabajo\videos\cayenne\V2"
Cuando NO usarlo: no mide el trafico real de red (no ve reintentos, ni lo que gasta el navegador, ni el subo de Drive);
es un cálculo sobre lo que hay en disco. Para el consumo real, mirar el contador del operador.
"""
import json
import pathlib
import sys

IMG = (".png", ".jpg", ".jpeg")
MEDIA = (".png", ".jpg", ".jpeg", ".mp4", ".mov", ".wav", ".mp3")


def main(proy):
    p = pathlib.Path(proy).resolve()
    if not p.exists():
        print("No existe:", p)
        return 1
    print("PROYECTO:", p.name)

    groups = {}
    for f in p.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in MEDIA:
            continue
        rel = f.relative_to(p).as_posix().split("/")
        top = rel[0] if len(rel) > 1 else "(raiz)"
        g = groups.setdefault((top, f.suffix.lower()), [0, 0])
        g[0] += 1
        g[1] += f.stat().st_size

    tot = sum(b for _, b in groups.values())
    print("\nmaterial del proyecto, por carpeta y tipo:")
    for (top, ext), (n, b) in sorted(groups.items(), key=lambda x: -x[1][1]):
        print(f"  {top:<20} {ext:<6} x{n:>4}  {b/1e6:>8.1f} MB")
    print(f"  TOTAL en disco: {tot/1e6:.1f} MB")

    takes = p / "TAKES"
    if takes.exists():
        clips = [f for f in takes.rglob("*.mp4") if "_test" not in f.parts]
        if clips:
            s = sorted(f.stat().st_size for f in clips)
            print(f"\nDESCARGAS de video (clips generados en TAKES): {len(clips)} clips, {sum(s)/1e6:.1f} MB")
            print(f"  por clip: min {s[0]/1e6:.2f}  mediana {s[len(s)//2]/1e6:.2f}  max {s[-1]/1e6:.2f} MB")
        res = {}
        for j in (takes / "_jobs").glob("*.json"):
            try:
                d = json.loads(j.read_text(encoding="utf-8"))
            except Exception:
                continue
            for jo in d.get("jobs", []):
                k = f"{jo.get('kind')}/{jo.get('resolution')}/{jo.get('duration')}s"
                res[k] = res.get(k, 0) + 1
        if res:
            print(f"  llamadas de generacion registradas: {sum(res.values())}")
            for k, v in sorted(res.items(), key=lambda x: -x[1]):
                print(f"    {k}: {v}")

    print("\nlo que se SUBE a la API (frames iniciales, hojas, swaps):")
    up = 0
    for c in ("TOMAS", "STILLS", "CAST", "ENV", "POSES"):
        d = p / c
        if not d.exists():
            continue
        imgs = [f for f in d.rglob("*") if f.suffix.lower() in IMG]
        if imgs:
            b = sum(f.stat().st_size for f in imgs)
            up += b
            print(f"  {c:<10} x{len(imgs):>4}  {b/1e6:>8.1f} MB")
    if up:
        print(f"  subida estimada si cada imagen se manda una vez (base64 x1,33): {up*1.33/1e6:.1f} MB")

    ref = p / "REF"
    if ref.exists():
        vids = [f for f in ref.rglob("*.mp4")]
        if vids:
            print(f"\nvideo de REFERENCIA (se baja de Drive, y se sube a Gemini si se hace arco_gemini): {sum(f.stat().st_size for f in vids)/1e6:.1f} MB")

    stt = p / "_mesa_local" / "stt"
    if stt.exists():
        n = len(list(stt.iterdir()))
        print(f"\nQC de voz (subidas a ElevenLabs): {n} resultados registrados (cada uno sube un clip)")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    sys.exit(main(sys.argv[1]))
