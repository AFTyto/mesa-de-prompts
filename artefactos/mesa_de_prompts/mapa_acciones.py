r"""Mesa de prompts - MAPA DE ACCIONES de una toma.

Para que Claude entienda cada accion de un corte del original sin gastar tokens en muchos fotogramas sueltos: saca un fotograma cada
0,5 s (sin saltos grandes), los pone en una cuadricula con su segundo y, si se pide, las palabras que suenan en cada instante, y lo
guarda como UNA imagen (6 columnas x 3 filas = 18 fotogramas por hoja; si el corte es largo, varias hojas).

Uso (desde trabajo/videos/<Vxx>/):
  python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_acciones.py T21            # CLIPS/orig/T21.mp4 -> CLIPS/mapa/T21_mapa1.jpg ...
  python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_acciones.py T21 --ini 2 --fin 5 --paso 0.2   # zoom a una accion rapida
  python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_acciones.py T21 --palabras  # + palabras del audio (ElevenLabs STT, ~centimos)
  python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_acciones.py T01 T02 T03     # varias tomas
Opciones: --paso 0.5 (s entre fotogramas) --cols 6 --filas 3 --ancho 240 --clip ruta.mp4 (otro video en vez de CLIPS/orig/<T>.mp4)
Las palabras se guardan en CLIPS/mapa/<T>.palabras.json (no se vuelve a pagar el STT). La clave se lee del entorno o de la variable
de usuario ELEVENLABS_API_KEY; nunca se imprime.
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("tomas", nargs="+", help="T21 T22 ... (o un nombre libre si se pasa --clip)")
ap.add_argument("--proyecto", default=".")
ap.add_argument("--clip", help="ruta del video (por defecto CLIPS/orig/<T>.mp4)")
ap.add_argument("--paso", type=float, default=0.5)
ap.add_argument("--ini", type=float, default=0.0)
ap.add_argument("--fin", type=float, default=None)
ap.add_argument("--cols", type=int, default=6)
ap.add_argument("--filas", type=int, default=3)
ap.add_argument("--ancho", type=int, default=240)
ap.add_argument("--palabras", action="store_true", help="añade las palabras de cada instante (ElevenLabs STT)")
a = ap.parse_args()
PROY = pathlib.Path(a.proyecto).resolve()
REPO = pathlib.Path(__file__).resolve().parents[3]
OUT = PROY / "CLIPS" / "mapa"


def fuente(tam):
    for n in ("arialbd.ttf", "C:/Windows/Fonts/arialbd.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(n, tam)
        except Exception:
            pass
    return ImageFont.load_default()


def duracion(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).decode().strip())


def clave():
    v = os.environ.get("ELEVENLABS_API_KEY")
    if v:
        return v
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
        return winreg.QueryValueEx(k, "ELEVENLABS_API_KEY")[0]


def palabras(t, clip):
    cache = OUT / f"{t}.palabras.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    spec = importlib.util.spec_from_file_location("qc", REPO / ".claude" / "skills" / "drama-ad-machine" / "scripts" / "qc.py")
    qc = importlib.util.module_from_spec(spec)
    argv0 = sys.argv
    sys.argv = [argv0[0]]
    spec.loader.exec_module(qc)
    sys.argv = argv0
    res = qc.transcribe_elevenlabs(str(clip), clave())
    ws = [{"t": w["text"], "i": w["start"], "f": w["end"]} for w in (res.get("words") or []) if w.get("type", "word") == "word" and "end" in w]
    cache.write_text(json.dumps(ws, ensure_ascii=False), encoding="utf-8")
    return ws


def hoja(frames, ancho, alto, cols, filas, ws, nombre):
    f1, f2 = fuente(15), fuente(14)
    img = Image.new("RGB", (cols * ancho, filas * alto), (20, 20, 20))
    d = ImageDraw.Draw(img)
    for k, (t, p) in enumerate(frames):
        x, y = (k % cols) * ancho, (k // cols) * alto
        img.paste(Image.open(p).convert("RGB").resize((ancho, alto)), (x, y))
        d.rectangle([x, y, x + 46, y + 20], fill=(0, 0, 0))
        d.text((x + 3, y + 2), f"{t:.1f}s", font=f1, fill=(255, 230, 0))
        if ws:
            dicho = " ".join(w["t"] for w in ws if t - a.paso / 2 <= w["i"] < t + a.paso / 2)
            if dicho:
                lin = textwrap.wrap(dicho, 22)[:3]
                h = 17 * len(lin) + 4
                d.rectangle([x, y + alto - h, x + ancho, y + alto], fill=(0, 0, 0))
                for j, l in enumerate(lin):
                    d.text((x + 4, y + alto - h + 2 + 17 * j), l, font=f2, fill=(255, 255, 255))
        d.rectangle([x, y, x + ancho - 1, y + alto - 1], outline=(60, 60, 60))
    img.save(nombre, quality=85)


OUT.mkdir(parents=True, exist_ok=True)
for t in a.tomas:
    clip = pathlib.Path(a.clip) if a.clip else PROY / "CLIPS" / "orig" / f"{t}.mp4"
    if not clip.exists():
        print(f"[{t}] no existe {clip}")
        continue
    dur = duracion(clip)
    fin = min(a.fin if a.fin is not None else dur, dur)
    tmp = OUT / f"_tmp_{t}"
    tmp.mkdir(exist_ok=True)
    tiempos, x = [], a.ini
    while x < fin - 0.02:
        tiempos.append(round(x, 3))
        x += a.paso
    frames = []
    for i, tt in enumerate(tiempos):
        p = tmp / f"f{i:03d}.jpg"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{tt:.3f}", "-i", str(clip), "-frames:v", "1", "-vf", f"scale={a.ancho}:-2", "-q:v", "3", str(p)], check=True)
        if p.exists():
            frames.append((tt, p))
    if not frames:
        print(f"[{t}] sin fotogramas")
        continue
    w0, h0 = Image.open(frames[0][1]).size
    ws = palabras(t, clip) if a.palabras else None
    por_hoja = a.cols * a.filas
    suf = "" if (a.ini == 0 and a.fin is None and a.paso == 0.5) else f"_{a.ini:g}-{fin:g}_p{a.paso:g}"
    hojas = []
    for n in range(0, len(frames), por_hoja):
        trozo = frames[n:n + por_hoja]
        filas = (len(trozo) + a.cols - 1) // a.cols
        nom = OUT / f"{t}{suf}_mapa{n // por_hoja + 1}.jpg"
        hoja(trozo, w0, h0, a.cols, filas, ws, nom)
        hojas.append(str(nom))
    for p in tmp.glob("*.jpg"):
        p.unlink()
    tmp.rmdir()
    print(f"[{t}] {dur:.1f} s, {len(frames)} fotogramas cada {a.paso:g} s -> " + ", ".join(hojas))
