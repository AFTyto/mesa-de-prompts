r"""ESCALADOR PORTABLE 360p/720p -> 1080p (sin ComfyUI, sin CUDA obligatoria: vale para AMD, NVIDIA, Intel y CPU).

QUE HACE
  Coge un video vertical (360p, 720p...) y lo deja en 1080x1920 con el mismo metodo que el flujo "upscale basic" de ComfyUI:
  RECETA IDENTICA al flujo "upscale basic" de ComfyUI: rama A = lanczos directo a 1080 (35 %) + rama B = 2xNomosUni_span_multijpg_ldl (ONNX, modelos/) y lanczos a 1080 (65 %),
  mezcladas con ImageBlend normal 0,65, mas el grano fino del flujo (casi invisible). Mismo audio y mismos fps. --sin-mezcla / --sin-grano la simplifican.
  Si el video ya es >= al ancho pedido, se COPIA tal cual (los paquetes, Flow y lo hecho a mano no se reescalan).

COMO SE USA (cualquier PC con Python 3.9+; la primera vez se prepara solo, tarda 1-3 min y necesita internet para pip)
  python escalar.py <video.mp4>                    -> <video>_1080.mp4 al lado del original
  python escalar.py <video.mp4> -o carpeta_salida  -> en otra carpeta, con el nombre original
  python escalar.py <video.mp4> --ancho 1080       (por defecto 1080; el alto sale de la proporcion, 1080x1920 en 9:16)
  python escalar.py --probar [video.mp4]           -> sin video: crea una carta de ajuste 360p (barras de colores, NO es una escena); con video: prueba con el tuyo. Crea un video de prueba 360p, lo escala y dice si funciona y a que velocidad
  python escalar.py --info                         -> dice que aceleradores ve (DirectML / CUDA / CPU) y que ffmpeg usa
  Opciones: --motor dml|cuda|cpu (forzar; por defecto elige el mejor disponible), --tile 512 (tamano de tesela; 0 = fotograma entero),
            --crf 14 (calidad del mp4 de salida, menor = mejor), --sin-mezcla, --sin-grano, --estado fichero.json (progreso para otra herramienta).
  Ultima linea impresa: "OK <ruta de salida> | entrada WxH (360p) -> salida WxH | N fotogramas en T s (X fps) | motor ..." o "ERROR ...".

PRIMERA EJECUCION: crea una carpeta .venv junto a este fichero e instala alli onnxruntime-directml (Windows) u onnxruntime (resto),
  numpy e imageio-ffmpeg (trae su propio ffmpeg; si ya hay ffmpeg en el PATH se usa ese). No toca el Python del sistema.
EL MODELO viaja en modelos/2xNomosUni_span_multijpg_ldl.onnx (1,6 MB, convertido del .safetensors original; diferencia maxima 3e-5).
  Si falta, mira LEEME.md (convertir_modelo.py lo regenera).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
VENV = AQUI / ".venv"
MODELO = AQUI / "modelos" / "2xNomosUni_span_multijpg_ldl.onnx"
FACTOR_MODELO = 2
# Receta = flujo "upscale basic" de ComfyUI (user/default/workflows/upscale basic.json):
#   rama A: lanczos directo al ancho final (35 %)  +  rama B: 2xNomosUni y lanczos al ancho final (65 %)  -> ImageBlend "normal" 0,65
#   despues, grano fino (Film Grain: cantidad 0,015, tamano 0,1, color 0, sombras 0,2, Smooth) = ruido de ~0,2 niveles de 255.
PESO_NOMOS = 0.65
GRANO = {"cantidad": 0.015, "tamano": 0.1, "color": 0.0, "sombras": 0.2}


def _pcg(v):
    import numpy as np
    st = v * np.uint32(747796405) + np.uint32(2891336453)
    w = ((st >> ((st >> np.uint32(28)) + np.uint32(4))) ^ st) * np.uint32(277803737)
    return (w >> np.uint32(22)) ^ w


def _gauss(px, py, off=0):
    import numpy as np
    h = _pcg(px + _pcg(py))
    s = sum(_pcg(h + np.uint32(off + k)).astype(np.float64) / 4294967295.0 for k in range(4))
    return (s - 2.0) * 0.7


def campo_grano(w, h):
    """Replica del shader Film Grain (modo Smooth, monocromo): ruido que solo depende de la posicion; se calcula una vez."""
    import numpy as np
    gx = (np.arange(w, dtype=np.float64)[None, :] + 0.5) / max(GRANO["tamano"], 0.01)
    gy = (np.arange(h, dtype=np.float64)[:, None] + 0.5) / max(GRANO["tamano"], 0.01)
    ix, iy = np.floor(gx), np.floor(gy)
    fx, fy = gx - ix, gy - iy
    q = lambda f: f * f * f * (f * (f * 6.0 - 15.0) + 10.0)
    fx, fy = q(fx), q(fy)
    ix, iy = ix.astype(np.uint32), iy.astype(np.uint32)
    one = np.uint32(1)
    a = _gauss(ix + 0 * iy, iy + 0 * ix)
    b = _gauss(ix + one + 0 * iy, iy + 0 * ix)
    cc = _gauss(ix + 0 * iy, iy + one + 0 * ix)
    d = _gauss(ix + one + 0 * iy, iy + one + 0 * ix)
    top = a + (b - a) * fx
    bot = cc + (d - cc) * fx
    return ((top + (bot - top) * fy) * GRANO["cantidad"] * 0.15).astype(np.float32)


# ----------------------------------------------------------------------------- preparar entorno
def _py_venv():
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def _paquetes():
    ort = "onnxruntime-directml" if sys.platform == "win32" else "onnxruntime"
    return [ort, "numpy", "imageio-ffmpeg", "pillow"]


def asegurar_entorno():
    """Usa SIEMPRE su propio .venv (asi se comporta igual en cualquier PC y no depende de lo que haya instalado en el sistema).
    Si no esta dentro de el: lo crea si hace falta, instala las librerias y se relanza alli."""
    if Path(sys.prefix).resolve() == VENV.resolve():
        try:
            import numpy  # noqa: F401
            import onnxruntime as ort
            import imageio_ffmpeg  # noqa: F401
            import PIL  # noqa: F401
            ort.set_default_logger_severity(4)
            return
        except Exception:
            sys.exit("ERROR el .venv existe pero faltan librerias; borra la carpeta .venv y vuelve a lanzar")
    if not _py_venv().exists():
        print("[preparando] creando .venv ...", flush=True)
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV)])
    ok = subprocess.run([str(_py_venv()), "-c", "import numpy, onnxruntime, imageio_ffmpeg, PIL"], capture_output=True).returncode == 0
    if not ok:
        print("[preparando] instalando", " ".join(_paquetes()), "(solo la primera vez) ...", flush=True)
        subprocess.check_call([str(_py_venv()), "-m", "pip", "install", "-q", "--disable-pip-version-check", *_paquetes()])
    sys.exit(subprocess.call([str(_py_venv()), str(Path(__file__).resolve()), *sys.argv[1:]]))


# ----------------------------------------------------------------------------- ffmpeg y datos del video
def ffmpeg_exe():
    f = shutil.which("ffmpeg")
    if f:
        return f
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def datos_video(ruta):
    """Ancho, alto, fps y si tiene audio, leyendo la salida de `ffmpeg -i` (no hace falta ffprobe)."""
    r = subprocess.run([ffmpeg_exe(), "-hide_banner", "-i", str(ruta)], capture_output=True, text=True, errors="replace")
    t = r.stderr
    m = re.search(r"Video:.*?,\s*(\d{2,5})x(\d{2,5})", t)
    if not m:
        raise RuntimeError("no encuentro una pista de video en " + str(ruta) + "\n" + t[-300:])
    w, h = int(m.group(1)), int(m.group(2))
    rot = re.search(r"rotate\s*:\s*(-?\d+)", t) or re.search(r"displaymatrix: rotation of (-?[\d.]+)", t)
    if rot and abs(int(float(rot.group(1)))) in (90, 270):
        w, h = h, w
    f = re.search(r"([\d.]+)\s*fps", t)
    fps = float(f.group(1)) if f else 25.0
    d = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", t)
    dur = int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3)) if d else 0.0
    return {"ancho": w, "alto": h, "fps": fps, "audio": " Audio:" in t, "duracion": dur}


def etiqueta_resolucion(w, h):
    lado = min(w, h)
    for etq, v in (("360p", 360), ("480p", 480), ("540p", 540), ("720p", 720), ("1080p", 1080)):
        if abs(lado - v) <= 12:
            return etq
    return f"{lado}p"


# ----------------------------------------------------------------------------- motor
def crear_sesion(motor):
    import onnxruntime as ort
    disp = ort.get_available_providers()
    orden = {"cuda": ["CUDAExecutionProvider"], "dml": ["DmlExecutionProvider"], "cpu": []}
    if motor == "auto":
        pref = [p for p in ("CUDAExecutionProvider", "DmlExecutionProvider", "ROCMExecutionProvider", "MIGraphXExecutionProvider") if p in disp]
    else:
        pref = [p for p in orden[motor] if p in disp]
        if motor != "cpu" and not pref:
            print(f"[aviso] el motor '{motor}' no esta disponible ({disp}); uso CPU", flush=True)
    so = ort.SessionOptions()
    so.enable_mem_pattern = False
    so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    so.log_severity_level = 3
    if not MODELO.exists():
        raise RuntimeError(f"falta el modelo {MODELO} (ver LEEME.md, convertir_modelo.py)")
    s = ort.InferenceSession(str(MODELO), so, providers=pref + ["CPUExecutionProvider"])
    return s, s.get_providers()[0]


def _inferir(sesion, bloque):
    """bloque: (h, w, 3) uint8 -> (2h, 2w, 3) uint8."""
    import numpy as np
    x = bloque.astype(np.float32).transpose(2, 0, 1)[None] / 255.0
    y = sesion.run(None, {"entrada": x})[0][0]
    return np.clip(y * 255.0 + 0.5, 0, 255).astype(np.uint8).transpose(1, 2, 0)


def escalar_fotograma(sesion, fr, tile):
    """Duplica el fotograma. Con tile>0 y fotograma mayor que la tesela, trabaja por teselas de tamano FIJO (mas estable en GPU AMD)."""
    import numpy as np
    h, w, _ = fr.shape
    if not tile or (h <= tile and w <= tile):
        return _inferir(sesion, fr)
    PAD = 16
    salida = np.zeros((h * FACTOR_MODELO, w * FACTOR_MODELO, 3), np.uint8)
    paso = tile - 2 * PAD
    marco = np.pad(fr, ((PAD, PAD + tile), (PAD, PAD + tile), (0, 0)), mode="reflect")
    for y0 in range(0, h, paso):
        for x0 in range(0, w, paso):
            t = marco[y0:y0 + tile, x0:x0 + tile]
            r = _inferir(sesion, t)
            hh, ww = min(paso, h - y0), min(paso, w - x0)
            f = FACTOR_MODELO
            salida[y0 * f:(y0 + hh) * f, x0 * f:(x0 + ww) * f] = r[PAD * f:(PAD + hh) * f, PAD * f:(PAD + ww) * f]
    return salida


# ----------------------------------------------------------------------------- flujo principal
def escalar(entrada, salida, ancho=1080, motor="auto", tile=512, crf=14, estado=None, mezcla=True, grano=True):
    import numpy as np
    from PIL import Image
    entrada, salida = Path(entrada), Path(salida)
    d = datos_video(entrada)
    w, h = d["ancho"], d["alto"]
    etq = etiqueta_resolucion(w, h)

    def informa(frac, texto):
        if estado:
            Path(estado).write_text(json.dumps({"fraccion": round(frac, 3), "texto": texto, "entrada": f"{w}x{h} ({etq})"}), encoding="utf-8")

    salida.parent.mkdir(parents=True, exist_ok=True)
    if w >= ancho:
        if entrada.resolve() != salida.resolve():
            shutil.copy2(entrada, salida)
        informa(1.0, "ya tiene 1080 o mas: copiado sin tocar")
        return f"OK {salida} | entrada {w}x{h} ({etq}) ya >= {ancho} de ancho: COPIADO sin reescalar"
    alto_f = int(round(h * ancho / w / 2)) * 2
    sesion, prov = crear_sesion(motor)
    ff = ffmpeg_exe()
    total = max(1, int(round(d["duracion"] * d["fps"])))
    leer = subprocess.Popen([ff, "-v", "error", "-i", str(entrada), "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    cmd = [ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ancho}x{alto_f}", "-r", str(d["fps"]), "-i", "-"]
    if d["audio"]:
        cmd += ["-i", str(entrada)]
    cmd += ["-map", "0:v"] + (["-map", "1:a", "-c:a", "aac", "-b:a", "192k"] if d["audio"] else [])
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    if d["audio"]:
        cmd += ["-shortest"]
    cmd += [str(salida)]
    esc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n, t0, tam = 0, time.time(), w * h * 3
    ruido = campo_grano(ancho, alto_f) if grano else None
    LZ = Image.LANCZOS
    peso = PESO_NOMOS if mezcla else 1.0
    try:
        while True:
            buf = leer.stdout.read(tam)
            if len(buf) < tam:
                break
            fr = np.frombuffer(buf, np.uint8).reshape(h, w, 3)
            duplo = escalar_fotograma(sesion, fr, tile)                                   # rama B: Nomos 2x
            b = np.asarray(Image.fromarray(duplo).resize((ancho, alto_f), LZ), np.float32)  # ... y lanczos al ancho final
            if mezcla:
                a = np.asarray(Image.fromarray(fr).resize((ancho, alto_f), LZ), np.float32)  # rama A: solo lanczos
                b = a * (1.0 - peso) + b * peso                                             # ImageBlend normal, 0,65 Nomos
            if ruido is not None:
                luma = (b[..., 0] * 0.2126 + b[..., 1] * 0.7152 + b[..., 2] * 0.0722) / 255.0
                b = b + (ruido * (1.0 - GRANO["sombras"] * luma) * 255.0)[..., None]
            esc.stdin.write(np.clip(b + 0.5, 0, 255).astype(np.uint8).tobytes())
            n += 1
            if n % 5 == 0 or n == total:
                informa(min(0.99, n / total), f"fotograma {n}/{total}")
                print(f"PROGRESO {n}/{total}", flush=True)
        esc.stdin.close()
        if esc.wait() != 0:
            raise RuntimeError("ffmpeg no pudo codificar la salida")
    finally:
        leer.kill()
    t = time.time() - t0
    informa(1.0, "terminado")
    return f"OK {salida} | entrada {w}x{h} ({etq}) -> salida {ancho}x{alto_f} | receta {'65% Nomos + 35% lanczos' if mezcla else 'solo Nomos'}{' + grano' if grano else ''} | {n} fotogramas en {t:.1f} s ({n / max(t, 1e-6):.1f} fps) | motor {prov}"


def probar(args):
    d = AQUI / "_prueba"
    d.mkdir(exist_ok=True)
    if args.video:  # --probar con un video propio: lo escala de verdad y comprueba el resultado
        v = Path(args.video)
        print(escalar(v, d / (v.stem + "_1080.mp4"), args.ancho, args.motor, args.tile, args.crf, None, not args.sin_mezcla, not args.sin_grano))
        d2 = datos_video(d / (v.stem + "_1080.mp4"))
        print(f"PRUEBA CON TU VIDEO: salida {d2['ancho']}x{d2['alto']}, audio {'si' if d2['audio'] else 'NO'} -> {d / (v.stem + '_1080.mp4')}")
        return
    src = d / "prueba_360p.mp4"
    subprocess.check_call([ffmpeg_exe(), "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=360x640:rate=24:duration=3",
                           "-f", "lavfi", "-i", "sine=frequency=440:duration=3", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(src)])
    print(escalar(src, d / "prueba_360p_1080.mp4", args.ancho, args.motor, args.tile, args.crf, None, not args.sin_mezcla, not args.sin_grano))
    d2 = datos_video(d / "prueba_360p_1080.mp4")
    ok = d2["ancho"] == args.ancho and d2["audio"]
    print(("PRUEBA CORRECTA" if ok else "PRUEBA CON PROBLEMAS") + f": salida {d2['ancho']}x{d2['alto']}, audio {'si' if d2['audio'] else 'NO'}")


def info():
    import onnxruntime as ort
    print("Aceleradores de onnxruntime:", ort.get_available_providers())
    print("ffmpeg:", ffmpeg_exe())
    print("modelo:", MODELO, "OK" if MODELO.exists() else "FALTA")
    _, prov = crear_sesion("auto")
    print("motor que usaria:", prov)


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Escala un video a 1080 con 2xNomosUni (ONNX), sin ComfyUI.")
    ap.add_argument("video", nargs="?")
    ap.add_argument("-o", "--salida", help="carpeta de salida (nombre original) o fichero .mp4")
    ap.add_argument("--ancho", type=int, default=1080)
    ap.add_argument("--motor", choices=["auto", "dml", "cuda", "cpu"], default="auto")
    ap.add_argument("--tile", type=int, default=512)
    ap.add_argument("--crf", type=int, default=14)
    ap.add_argument("--estado")
    ap.add_argument("--sin-mezcla", action="store_true", help="solo Nomos (sin la rama lanczos 35 %%)")
    ap.add_argument("--sin-grano", action="store_true", help="sin el grano fino del flujo")
    ap.add_argument("--probar", action="store_true")
    ap.add_argument("--info", action="store_true")
    a = ap.parse_args()
    asegurar_entorno()
    try:
        if a.info:
            return info()
        if a.probar:
            return probar(a)
        if not a.video:
            ap.error("falta el video (o usa --probar / --info)")
        v = Path(a.video)
        if a.salida:
            s = Path(a.salida)
            s = s if s.suffix.lower() in (".mp4", ".mov", ".m4v", ".mkv", ".webm") else s / v.name   # un fichero de video (no solo .mp4: los clips de Flow/Seedance son .mov) o una carpeta
        else:
            s = v.with_name(v.stem + "_1080.mp4")
        print(escalar(v, s, a.ancho, a.motor, a.tile, a.crf, a.estado, not a.sin_mezcla, not a.sin_grano))
    except Exception as e:  # una sola linea final facil de leer por otra herramienta
        print("ERROR", type(e).__name__, str(e)[:400])
        sys.exit(1)


if __name__ == "__main__":
    main()
