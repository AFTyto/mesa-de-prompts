"""Clava el primer y el ultimo fotograma de un clip generado (Omni inicio->fin) a dos imagenes EXACTAS.

Omni respeta inicio y fin "casi" (deriva de 2-8 sobre 255 en V812): en el corte con el plano de al lado se nota. Esto deja el
fotograma 0 y el ultimo identicos a las imagenes dadas y mezcla N fotogramas hacia el contenido generado, asi no hay salto.
Salida: 1080x1920, 25 fps, SIN audio (-an), H.264 crf 14.

Uso (desde la raiz del repo):
  python herramientas/video/clavar_bordes.py clip.mp4 ini.png fin.png salida.mp4 [--mezcla 6] [--fps 25] [--size 1080x1920]
  ini/fin pueden ser un fotograma de un video: "base.mp4@2092" (indice de fotograma, empieza en 0).
Imprime el error medio (0-255) de los bordes contra las imagenes: debe salir ~0-1 (compresion).
"""
import argparse, subprocess, sys, numpy as np
from PIL import Image


def cargar_img(spec, w, h):
    if "@" in spec and spec.lower().split("@")[0].endswith((".mp4", ".mov")):
        v, n = spec.rsplit("@", 1)
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", v, "-vf", f"select=eq(n\\,{int(n)}),scale={w}:{h}:flags=lanczos,format=rgb24",
                                       "-frames:v", "1", "-f", "rawvideo", "-"])
        return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.float32)
    return np.asarray(Image.open(spec).convert("RGB").resize((w, h), Image.LANCZOS), dtype=np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip"); ap.add_argument("ini"); ap.add_argument("fin"); ap.add_argument("out")
    ap.add_argument("--mezcla", type=int, default=6); ap.add_argument("--fps", type=int, default=25); ap.add_argument("--size", default="1080x1920")
    a = ap.parse_args()
    w, h = map(int, a.size.split("x"))
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", a.clip, "-vf", f"fps={a.fps},scale={w}:{h}:flags=lanczos,format=rgb24", "-f", "rawvideo", "-"])
    fr = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(np.float32)
    n = len(fr); m = min(a.mezcla, n // 2 - 1)
    ini = cargar_img(a.ini, w, h); fin = cargar_img(a.fin, w, h)
    for i in range(m + 1):          # i=0 -> exacto; i=m -> contenido generado
        t = i / (m + 1) if i < m + 1 else 1
        fr[i] = ini * (1 - t) + fr[i] * t if i else ini
        j = n - 1 - i
        fr[j] = fin * (1 - t) + fr[j] * t if i else fin
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(a.fps), "-i", "-",
                          "-an", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", a.out], stdin=subprocess.PIPE)
    p.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes()); p.stdin.close(); p.wait()
    # verificacion: lee de vuelta el mp4
    r = subprocess.check_output(["ffmpeg", "-v", "error", "-i", a.out, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
    o = np.frombuffer(r, np.uint8).reshape(-1, h, w, 3).astype(np.float32)
    print(f"{a.out}: {len(o)} fr @{a.fps} | borde ini MAE {np.abs(o[0]-ini).mean():.2f} | borde fin MAE {np.abs(o[-1]-fin).mean():.2f}")


if __name__ == "__main__":
    sys.exit(main())
