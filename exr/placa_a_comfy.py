"""Deja una placa EXR (de Premiere o de Photoshop) lista para ComfyUI: imagen float32 y lienzo 16:9 o 9:16 montado, sin recortar nada.

Los EXR que escribe Premiere (ProEXR) traen canales con nombres raros («Layer 0.R», «Remove tool
edits.image.A») y cabeceras que ffmpeg / PyAV / OpenCV / Pillow / imageio NO saben leer; OpenImageIO
sí (esta herramienta lo instala solo en `_libs/` la primera vez, sin tocar el python de ComfyUI).

Qué hace, en orden:
  1. Lee la imagen APILANDO LAS CAPAS DEL ARCHIVO. Un EXR exportado desde Photoshop no está aplanado:
     cada capa del documento es un grupo de canales («Layer 0.R/.G/.B», «Remove tool edits.…») y lo que se
     ve es el resultado de apilarlos de abajo hacia arriba, en el orden en que el archivo los escribió.
     Coger solo «Layer 0» devuelve la placa ORIGINAL, sin la edición. Los grupos «<capa>.image» son los
     datos internos de una edición viva: se ignoran porque apilados dejan un parche visible. Con --capa se
     fuerza un grupo y con --con-image se apilan también esos datos.
  2. Quita las barras negras de letterbox si las hay (filas/columnas con media ~0 y corte duro).
  3. Recupera los píxeles reales que Premiere dejó fuera del cuadro (el dataWindow llega más lejos
     que el displayWindow: en Still001 había 25 px de imagen a cada lado que se habían perdido).
  4. Monta el lienzo 16:9 EXACTO más pequeño que contiene la placa y múltiplo de 16 (solo existe con
     256·n x 144·n), que es lo que piden los nodos de Klein. La placa entra 1:1: no se escala ni corta.
  5. Escribe en la carpeta `input` de ComfyUI:
       <nombre>.exr            float32, canales R/G/B, valores intactos (ni gamma ni perfil tocados)
       <nombre>_mascara.png    blanco = lo que hay que generar (el relleno), negro = la placa intacta

Comprobado: PyAV (el que usa LoadImage de ComfyUI) lee el EXR que escribe esta herramienta y conserva
los valores float, incluidos >1 y negativos.

Con esos dos archivos el flujo en ComfyUI es: LoadImage(.exr) + LoadImage(.png) -> ImageToMask ->
NKDKleinPresampling (máscara conectada, Resize OFF) -> KSampler -> VAEDecode -> NKDKleinPostsampling
-> SaveImageAdvanced (exr, 32-bit float, input_color_space=linear). El esquema de nodos con los valores
concretos está en ESQUEMA-EXR-16x9.md (carpeta del proyecto).

uso (python con numpy; vale el de ComfyUI: "I:\\IA LOCAL\\ComfyUI\\Comfy MAIN\\python_embeded\\python.exe"):
  python herramientas/exr/placa_a_comfy.py <placa.exr> <nombre_salida> [opciones]

  --capa Layer 0            usa solo ese grupo de canales (por defecto se apilan, como en el programa)
  --con-image               apila también los grupos «<capa>.image» de Photoshop (sus datos internos)
  --region contenido        contenido (por defecto) | cuadro (tal cual lo exportó Premiere)
  --umbral 0.00005          media de una fila/columna por debajo de la cual se considera barra negra
  --extiende 96             px máximos a recuperar fuera del cuadro
  --canvas 2304x1296        lienzo a la fuerza. 16:9 exacto y múltiplo de 16 SOLO con 256n x 144n:
                          1792x1008 (1,8 MP) · 2048x1152 (2,4 MP) · 2304x1296 (3,0 MP) · 3840x2160.
                          Por defecto: el 16:9 mínimo que contiene la placa sin tocarla.
  --ajusta                si el lienzo pedido es más pequeño que la placa, la reduce (lanczos) y avisa
                          del factor. Con esto se puede trabajar a 2048x1152 y luego --pegar.
  --pegar <EXR>          SEGUNDA PASADA. Le das el EXR que salió de ComfyUI (aunque sea del lienzo
                          pequeño) y monta el resultado final: el relleno se escala a este lienzo con
                          lanczos y la placa NATIVA se pega encima, píxel a píxel. Es la forma de
                          generar barato sin perder el grano de la placa.
  --slide 0.5             desplazamiento respecto a CENTRAR EL CUADRO exportado (la composición no se
                          mueve): 0 = más abajo/izquierda · 0.5 = sin mover · 1 = más arriba/derecha
  --relleno smart         smart | gris | negro | blanco  (qué ve el modelo en el hueco)
  --umbral 0.00005        media de una fila/columna por debajo de la cual es barra negra
  --extiende 96           px máximos a recuperar fuera del cuadro (0 = no recuperar)
  --continuidad 4         cuánto puede variar el brillo de una fila de fuera respecto a la del borde
                          para ser la misma placa (evita tragarse datos basura del dataWindow)
  --compresion zip        zip | none | rle
  --input <carpeta>       carpeta input de ComfyUI (env COMFY_INPUT; por defecto Comfy MAIN)
  --dry-run               informa y no escribe

dos pasadas (generar en 2048x1152 y quedarse con la placa nativa):
  1. placa_a_comfy.py placa.exr trabajo --canvas 2048x1152 --ajusta    -> ComfyUI genera trabajo_00001_.exr
  2. placa_a_comfy.py placa.exr resultado --pegar "<ese EXR de ComfyUI>" --input <carpeta final>
"""
import argparse
import math
import os
import struct
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LIBS = os.path.join(HERE, "_libs")
INPUT_POR_DEFECTO = os.environ.get("COMFY_INPUT", r"I:\IA LOCAL\ComfyUI\Comfy MAIN\ComfyUI\input")
# Primarios Rec.709 + blanco D65: son además el valor por defecto de un EXR sin el atributo.
REC709 = (0.640, 0.330, 0.300, 0.600, 0.150, 0.060, 0.3127, 0.3290)


# ---------------------------------------------------------------- OpenImageIO
def oiio():
    """OpenImageIO, instalándolo en `_libs/` si falta."""
    try:
        import OpenImageIO
        return OpenImageIO
    except ImportError:
        if not os.path.isdir(LIBS) or not any(f.startswith("OpenImageIO") for f in os.listdir(LIBS)):
            print("instalo OpenImageIO en %s ..." % LIBS)
            # --no-deps: numpy ya lo trae el python (si no, el import de arriba lo avisa)
            subprocess.check_call([sys.executable, "-m", "pip", "install", "--target", LIBS,
                                   "--no-deps", "openimageio"])
        sys.path.insert(0, LIBS)
        import OpenImageIO
        return OpenImageIO


# ------------------------------------------------------------- cabecera EXR
def _cstr(f):
    out = bytearray()
    while True:
        b = f.read(1)
        if not b or b == b"\x00":
            break
        out += b
    return out.decode()


def cabecera(path):
    """dataWindow, displayWindow y chromaticities leídos de la cabecera: OpenImageIO no expone
    displayWindow en sus bindings de Python."""
    with open(path, "rb") as f:
        magic, _version = struct.unpack("<ii", f.read(8))
        if magic not in (20000630, 20000614):
            raise SystemExit("no es OpenEXR: %s" % path)
        attrs = {}
        while True:
            name = _cstr(f)
            if not name:
                break
            tname = _cstr(f)
            val = f.read(struct.unpack("<i", f.read(4))[0])
            if tname == "box2i":
                attrs[name] = struct.unpack("<4i", val)  # xmin ymin xmax ymax
            elif tname == "chromaticities":
                attrs[name] = struct.unpack("<8f", val)
            elif tname == "chlist":
                off, chans = 0, []
                while off < len(val):
                    n = val[off:].split(b"\x00", 1)[0].decode()
                    if not n:
                        break
                    off += len(n) + 1
                    ptype = struct.unpack("<i", val[off:off + 4])[0]
                    flags = val[off + 8] if off + 8 < len(val) else 0
                    off += 16  # pixel_type + pLinear/reserved + semantics + compression
                    chans.append((n, ptype, flags))
                attrs["channels"] = chans
            elif tname == "float":
                attrs[name] = struct.unpack("<%df" % (len(val) // 4), val)
            elif tname == "string":
                attrs[name] = val.decode(errors="replace")
    return attrs


# ------------------------------------------------------------------- lectura
def leer_capa(path, capa=None, con_image=False):
    """(rgb float64 (H,W,3), dataWindow(x,y), displayWindow|None, capas usadas, chromaticities|None,
    alfa float64 (H,W)|None).

    Un EXR exportado desde Photoshop NO está aplanado: cada capa del documento es un grupo de canales
    («Layer 0.R/.G/.B», «Remove tool edits.R/.G/.B/.A»). Lo que se ve en Photoshop es el resultado de
    apilar esos grupos de abajo hacia arriba, en el orden en que el archivo los escribió. Coger solo
    «Layer 0» devuelve la placa ORIGINAL: la edición (Quitar, reencuadre) está en los grupos de encima.

    Los grupos «<capa>.image» son los datos internos de una edición viva de Photoshop (el parche a partir
    del cual se generó): no son una capa visible y apilados dejan un parche fantasma, así que se ignoran
    salvo con --con-image. Con --capa se fuerza un solo grupo (comportamiento antiguo).
    """
    oi = oiio()
    hdr = cabecera(path)
    im = oi.ImageInput.open(path)
    if im is None:
        raise SystemExit("OpenImageIO no pudo abrir %s" % path)
    spec = im.spec()
    names = list(spec.channelnames)
    H, W = spec.height, spec.width

    def canales(idx):
        """Lee solo esos canales, en HALF (el formato con que están escritos: no se pierde nada).
        Leer los 12 canales de una placa grande son ~770 MB en float: mejor no."""
        if idx == sorted(idx) and idx[1] == idx[0] + 1 and idx[2] == idx[0] + 2:
            buf = im.read_image(idx[0], idx[2] + 1, oi.HALF)
        else:
            buf = im.read_image(oi.HALF)
            buf = np.asarray(buf).reshape(H, W, spec.nchannels)[:, :, idx]
        return np.asarray(buf).reshape(H, W, 3).astype(np.float64)

    def canal(i):
        """Un solo canal, en HALF (el formato con que están escritos: no se pierde nada)."""
        return np.asarray(im.read_image(i, i + 1, oi.HALF)).reshape(H, W).astype(np.float64)

    premul = {n: bool(f & 1) for n, _t, f in hdr.get("channels", [])}
    orden = []  # el orden en que el programa escribió los grupos = orden de capas, abajo -> arriba
    for n in [c[0] for c in hdr.get("channels", [])] or names:
        b = n.rsplit(".", 1)[0] if "." in n else n
        if b not in orden:
            orden.append(b)

    def lee_grupo(b):
        if not all(("%s.%s" % (b, c)) in names for c in "RGB"):
            return None
        rgb = canales([names.index("%s.%s" % (b, c)) for c in "RGB"])
        al = canal(names.index("%s.A" % b)) if "%s.A" % b in names else None
        pm = all(premul.get("%s.%s" % (b, c), True) for c in "RGB")
        return rgb, al, pm

    if capa:
        g = lee_grupo(capa)
        if g is None:
            raise SystemExit("el archivo no tiene la capa %s. grupos: %s" % (capa, ", ".join(orden)))
        rgb, alfa, _ = g
        return rgb, (spec.x, spec.y), hdr.get("displayWindow"), capa, hdr.get("chromaticities"), alfa

    print("capas del archivo (orden en que Photoshop las escribió, abajo -> arriba): %s"
          % ", ".join(orden))
    rgb = alfa = None
    usadas = []
    for b in orden:
        g = lee_grupo(b)
        if g is None:
            print("    %-24s sin R/G/B completa -> no aporta color, se ignora" % b)
            continue
        if b.endswith(".image") and not con_image:
            print("    %-24s datos internos de la edición viva -> se ignora (--con-image la apila)" % b)
            continue
        g_rgb, g_al, pm = g
        if g_al is None:
            rgb, alfa = g_rgb.copy(), None
            print("    %-24s opaca: cubre todo lo de debajo" % b)
        else:
            a = np.clip(g_al, 0.0, 1.0)
            src = g_rgb if pm else g_rgb * a[..., None]  # flags=1 -> viene premultiplicada
            if rgb is None:
                rgb, alfa = src.copy(), a.copy()
            else:
                rgb = src + rgb * (1.0 - a)[..., None]
                alfa = a + (1.0 if alfa is None else alfa) * (1.0 - a)
            print("    %-24s apilada con su alfa (%.1f%% opaco%s)"
                  % (b, 100.0 * (a > 0.5).mean(), "" if pm else ", alfa recta"))
        usadas.append(b)
    if rgb is None:
        raise SystemExit("no hay ninguna capa R/G/B que apilar. canales: %s" % names)
    return (rgb, (spec.x, spec.y), hdr.get("displayWindow"), " + ".join(usadas),
            hdr.get("chromaticities"), alfa)


def leer_float(path):
    """Lee un EXR propio (canales R/G/B planos) para comprobar lo escrito."""
    oi = oiio()
    im = oi.ImageInput.open(path)
    spec = im.spec()
    a = np.asarray(im.read_image(0, min(3, spec.nchannels), oi.FLOAT)).reshape(
        spec.height, spec.width, min(3, spec.nchannels))
    im.close()
    return a.astype(np.float64)


# ------------------------------------------------------------------ región
def _fila(a, al, r, x0, x1):
    return float(a[r, x0:x1 + 1].mean()), None if al is None else float(al[r, x0:x1 + 1].mean())


def _col(a, al, c, y0, y1):
    return float(a[y0:y1 + 1, c].mean()), None if al is None else float(al[y0:y1 + 1, c].mean())


def region_contenido(a, dw, disp, umbral, extiende, continuidad, al=None):
    """La parte del dataWindow que es imagen: el cuadro exportado, sin barras negras, y creciendo
    hacia fuera mientras lo de fuera siga siendo imagen. Índices del array (fila 0 = y mínima).

    Una fila/columna NO es imagen si está negra (media < umbral) o si la capa tiene alfa y ahí está
    transparente: fuera del cuadro Premiere no compuso en todas partes. `continuidad` es cuántas veces
    puede variar el brillo respecto a la fila del borde para seguir siendo la misma placa; evita
    tragarse datos sueltos que el dataWindow arrastra.
    """
    H, W = a.shape[0], a.shape[1]
    if disp is None:
        x0, y0, x1, y1 = 0, 0, W - 1, H - 1
    else:
        dx0, dy0, dx1, dy1 = disp
        x0, y0 = max(0, dx0 - dw[0]), max(0, dy0 - dw[1])
        x1, y1 = min(W - 1, dx1 - dw[0]), min(H - 1, dy1 - dw[1])

    def es_imagen(brillo, alfa):
        if brillo < umbral:
            return False
        return alfa is None or alfa >= 0.5

    quito = {"abajo": 0, "arriba": 0, "izq": 0, "der": 0}
    while y0 < y1 and not es_imagen(*_fila(a, al, y0, x0, x1)):
        y0 += 1
        quito["abajo"] += 1
    while y0 < y1 and not es_imagen(*_fila(a, al, y1, x0, x1)):
        y1 -= 1
        quito["arriba"] += 1
    while x0 < x1 and not es_imagen(*_col(a, al, x0, y0, y1)):
        x0 += 1
        quito["izq"] += 1
    while x0 < x1 and not es_imagen(*_col(a, al, x1, y0, y1)):
        x1 -= 1
        quito["der"] += 1

    def sigue(m, ref):
        if not es_imagen(*m):
            return False
        if ref[0] < umbral:  # el borde que tenemos es negro: no hay con qué comparar
            return False
        return m[0] <= ref[0] * continuidad

    gano = {"abajo": 0, "arriba": 0, "izq": 0, "der": 0}
    while extiende and y0 > 0 and gano["abajo"] < extiende and sigue(_fila(a, al, y0 - 1, x0, x1),
                                                                     _fila(a, al, y0, x0, x1)):
        y0 -= 1
        gano["abajo"] += 1
    while extiende and y1 < H - 1 and gano["arriba"] < extiende and sigue(_fila(a, al, y1 + 1, x0, x1),
                                                                          _fila(a, al, y1, x0, x1)):
        y1 += 1
        gano["arriba"] += 1
    while extiende and x0 > 0 and gano["izq"] < extiende and sigue(_col(a, al, x0 - 1, y0, y1),
                                                                   _col(a, al, x0, y0, y1)):
        x0 -= 1
        gano["izq"] += 1
    while extiende and x1 < W - 1 and gano["der"] < extiende and sigue(_col(a, al, x1 + 1, y0, y1),
                                                                       _col(a, al, x1, y0, y1)):
        x1 += 1
        gano["der"] += 1
    return (x0, y0, x1, y1), quito, gano


# ------------------------------------------------------------------ lienzo
def lienzo_16_9(w, h, vertical=False):
    """16:9 exacto y múltiplo de 16 solo con 256·n x 144·n (144 = 16·9). Es lo que pide el VAE.
    Con `vertical` el lienzo es 9:16: 144·n x 256·n (mismo razon, la placa centrada, relleno arriba/abajo)."""
    if vertical:
        n = max(math.ceil(w / 144.0), math.ceil(h / 256.0))
        return 144 * n, 256 * n, n
    n = max(math.ceil(w / 256.0), math.ceil(h / 144.0))
    return 256 * n, 144 * n, n


def colocar(w, rel, lienzo, slide):
    """Dónde empieza la placa dentro del lienzo (0 = pegada al borde izquierdo/abajo).

    El ancla es el CENTRO DEL CUADRO que exportó Premiere, no la caja de la placa: así la composición
    del plano no se mueve cuando se recuperan píxeles que había fuera del cuadro. `rel` es la posición
    del cuadro exportado relativa al inicio de la placa (en píxeles de la placa). El desplazamiento se
    recorta si la placa no cabría entera. `slide`: 0 = más a la izquierda/abajo · 0.5 = sin mover.
    """
    lo, hi = 0, lienzo - w
    if rel is None:
        return min(max((lienzo - w) // 2, lo), hi)
    base = int(round(lienzo / 2.0 - (rel[0] + rel[1]) / 2.0))
    base = min(max(base, lo), hi)
    movido = int(round((slide - 0.5) * (lienzo - w)))
    return min(max(base + movido, 0), lienzo - w)


def montar_lienzo(placa, cw, ch, x_off, y_off, relleno):
    """Coloca la placa 1:1 en el lienzo y rellena el hueco. Devuelve (lienzo, hueco_bool)."""
    ph, pw = placa.shape[0], placa.shape[1]
    lienzo = np.zeros((ch, cw, 3), dtype=np.float64)
    hueco = np.ones((ch, cw), dtype=bool)
    lienzo[y_off:y_off + ph, x_off:x_off + pw] = placa
    hueco[y_off:y_off + ph, x_off:x_off + pw] = False
    if not hueco.any():
        return lienzo, hueco
    if relleno == "negro":
        lienzo[hueco] = 0.0
    elif relleno == "blanco":
        lienzo[hueco] = 1.0
    elif relleno == "gris":
        lienzo[hueco] = 0.5
    else:  # smart: continúa la escena (cv2.inpaint solo acepta 8 bits con 3 canales)
        try:
            import cv2
            intacta = lienzo.copy()
            q = (np.clip(lienzo, 0.0, 1.0) * 255.0).astype(np.uint8)
            mask = (hueco * 255).astype(np.uint8)
            lienzo = cv2.inpaint(q, mask, 8, cv2.INPAINT_TELEA).astype(np.float64) / 255.0
            lienzo[~hueco] = intacta[~hueco]  # inpaint trabaja en 8 bits: la placa se devuelve tal cual
            print("   relleno: smart (cv2.inpaint Telea, la placa se restaura sin tocar)")
        except Exception as e:
            lienzo[hueco] = 0.0
            print("   relleno: negro (smart no disponible: %s)" % e)
    return lienzo, hueco


# ------------------------------------------------------------------ escritura
def escribir_exr(path, rgb, chroma, compresion):
    oi = oiio()
    h, w = rgb.shape[0], rgb.shape[1]
    spec = oi.ImageSpec(w, h, 3, oi.FLOAT)
    spec.channelnames = ["R", "G", "B"]
    spec.attribute("compression", compresion)
    spec.attribute("pixelAspectRatio", 1.0)
    if chroma is not None and any(abs(a - b) > 1e-3 for a, b in zip(chroma, REC709)):
        print("   AVISO: la placa tiene primarios distintos de Rec.709 %s y este binding no puede "
              "escribirlos; el EXR sale con los por defecto (Rec.709)." % (chroma,))
    out = oi.ImageOutput.create(path)
    if out is None or not out.open(path, spec):
        raise SystemExit("no pude escribir %s: %s" % (path, oi.geterror()))
    out.write_image(np.ascontiguousarray(rgb.astype(np.float32)))
    out.close()


def escribir_mascara(path, hueco):
    """La máscara como PNG de 8 bits (blanco = generar). Con Pillow: OpenImageIO no escribe PNG en
    este binding y reventaba al hacerlo."""
    from PIL import Image
    Image.fromarray((hueco * 255).astype(np.uint8)).save(path)


# --------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="placa EXR de Premiere -> entrada float32 de ComfyUI en 16:9")
    ap.add_argument("placa")
    ap.add_argument("nombre", help="nombre de los archivos de salida, sin extensión")
    ap.add_argument("--capa", default=None,
                    help="usa solo ese grupo de canales (los archivos con capas se apilan por defecto)")
    ap.add_argument("--con-image", action="store_true",
                    help="apila también los grupos «<capa>.image» de Photoshop (sus datos internos; "
                         "por defecto se ignoran porque dejan un parche visible)")
    ap.add_argument("--region", choices=["contenido", "cuadro"], default="contenido")
    ap.add_argument("--umbral", type=float, default=0.00005)
    ap.add_argument("--extiende", type=int, default=96)
    ap.add_argument("--canvas", default=None, help="p. ej. 2048x1152 (16:9 exacto y múltiplo de 16 solo con 256n x 144n)")
    ap.add_argument("--vertical", action="store_true",
                    help="el lienzo es 9:16 (144n x 256n): la placa centrada y el relleno va arriba y abajo")
    ap.add_argument("--ajusta", action="store_true",
                    help="permite REDUCIR la placa si el lienzo pedido es más pequeño (lanczos; avisa del factor)")
    ap.add_argument("--pegar", default=None, metavar="EXR_GENERADO",
                    help="segunda pasada: el relleno viene del EXR que salió de ComfyUI (puede ser de un "
                         "lienzo menor, se escala a este) y la placa nativa se pega encima")
    ap.add_argument("--continuidad", type=float, default=4.0,
                    help="cuánto puede variar el brillo de una fila/columna de fuera respecto a la del "
                         "borde para considerarla la misma placa")
    ap.add_argument("--slide", type=float, default=0.5,
                    help="desplazamiento respecto a centrar el cuadro exportado: 0 más abajo/izquierda, "
                         "0.5 sin mover (por defecto), 1 más arriba/derecha")
    ap.add_argument("--relleno", choices=["smart", "gris", "negro", "blanco"], default="smart")
    ap.add_argument("--compresion", choices=["zip", "none", "rle"], default="zip")
    ap.add_argument("--input", default=INPUT_POR_DEFECTO)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    rgb, dw, disp, capa, chroma, alfa = leer_capa(a.placa, a.capa, a.con_image)
    H, W = rgb.shape[0], rgb.shape[1]
    print("\n%s" % a.placa)
    print("  dataWindow %dx%d en x=%d y=%d · capa %s · float" % (W, H, dw[0], dw[1], capa))
    if disp:
        print("  displayWindow (lo que exportó Premiere): %dx%d" % (disp[2] - disp[0] + 1, disp[3] - disp[1] + 1))

    if disp:
        dx0, dy0, dx1, dy1 = disp
        fr = (max(0, dx0 - dw[0]), max(0, dy0 - dw[1]), min(W - 1, dx1 - dw[0]), min(H - 1, dy1 - dw[1]))
    else:
        fr = None
    if a.region == "cuadro" and fr:
        reg, quito, gano = fr, {}, {}
    else:
        reg, quito, gano = region_contenido(rgb, dw, disp, a.umbral, a.extiende, a.continuidad, alfa)
    x0, y0, x1, y1 = reg
    w, h = x1 - x0 + 1, y1 - y0 + 1
    print("  imagen: %dx%d (abs x %d..%d, y %d..%d) ratio %.4f"
          % (w, h, dw[0] + x0, dw[0] + x1, dw[1] + y0, dw[1] + y1, w / h))
    if quito:
        print("    barras negras quitadas: %(abajo)d abajo, %(arriba)d arriba, %(izq)d izq, %(der)d der" % quito)
        print("    recuperadas fuera del cuadro: %(abajo)d abajo, %(arriba)d arriba, %(izq)d izq, %(der)d der" % gano)
    print("  valores: min %.5f max %.5f (se copian tal cual, sin gamma ni perfil)"
          % (rgb[y0:y1 + 1, x0:x1 + 1].min(), rgb[y0:y1 + 1, x0:x1 + 1].max()))
    if alfa is not None:
        n = int((alfa[y0:y1 + 1, x0:x1 + 1] <= 0.001).sum())
        total = (y1 - y0 + 1) * (x1 - x0 + 1)
        print("  alfa en esa región: %s" % ("opaca entera" if n == 0 else
              "%d px transparentes (%.2f%%) -> la capa tiene huecos ahí" % (n, 100.0 * n / total)))

    if a.canvas:
        cw, ch = (int(v) for v in a.canvas.lower().split("x"))
        n = None
    else:
        cw, ch, n = lienzo_16_9(w, h, a.vertical)
    if n:
        print("  lienzo %s exacto: %dx%d (múltiplo de 16, n=%d) · %.2f MP"
              % ("9:16" if a.vertical else "16:9", cw, ch, n, cw * ch / 1e6))
    else:
        print("  lienzo: %dx%d (ratio %.4f) · %.2f MP" % (cw, ch, cw / ch, cw * ch / 1e6))

    placa = rgb[y0:y1 + 1, x0:x1 + 1]
    # posición del cuadro exportado relativa al inicio de la placa: es lo que se centra en el lienzo
    rel_x = (fr[0] - x0, fr[2] - x0) if fr else None
    rel_y = (fr[1] - y0, fr[3] - y0) if fr else None
    if cw < w or ch < h:
        if a.pegar:
            raise SystemExit("en modo --pegar la placa entra nativa: el lienzo %dx%d no la contiene "
                             "(hace falta %dx%d como mínimo)." % (cw, ch, w, h))
        if not a.ajusta:
            raise SystemExit("el lienzo %dx%d es más pequeño que la imagen %dx%d. O usas un lienzo "
                             "mayor (el %s mínimo sin tocar la placa es %dx%d) o pasas --ajusta para "
                             "reducirla." % (cw, ch, w, h, "9:16" if a.vertical else "16:9",
                                             *lienzo_16_9(w, h, a.vertical)[:2]))
        s = min(cw / w, ch / h)
        import cv2
        nw, nh = int(round(w * s)), int(round(h * s))
        placa = cv2.resize(placa, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
        if rel_x:
            rel_x = (int(round(rel_x[0] * s)), int(round(rel_x[1] * s)))
        if rel_y:
            rel_y = (int(round(rel_y[0] * s)), int(round(rel_y[1] * s)))
        w, h = nw, nh
        print("  AVISO --ajusta: la placa se reduce a %.3f (%dx%d). El grano original se re-muestrea: "
              "la placa deja de ser nativa." % (s, w, h))

    slide = min(1.0, max(0.0, a.slide))
    x_off = colocar(w, rel_x, cw, slide)
    y_off = colocar(h, rel_y, ch, slide)
    print("  el lienzo se centra en %s; la placa entra en x=%d y=%d"
          % ("el centro del cuadro exportado" if fr else "el centro de la placa", x_off, y_off))
    print("  se genera: %d px a la izq, %d a la der, %d abajo, %d arriba"
          % (x_off, cw - w - x_off, y_off, ch - h - y_off))

    if a.dry_run:
        print("\n(dry-run: no escribo nada)")
        return

    os.makedirs(a.input, exist_ok=True)
    if a.pegar:
        # El relleno lo generó ComfyUI en un lienzo más pequeño; se lleva a este tamaño con lanczos y
        # DESPUÉS se pega la placa nativa encima: los píxeles de la placa siguen siendo los suyos.
        gen = leer_float(a.pegar)
        gh, gw = gen.shape[0], gen.shape[1]
        import cv2
        if (gw, gh) != (cw, ch):
            if abs((cw / ch) - (gw / gh)) > 0.01:
                raise SystemExit("el archivo generado es %dx%d (ratio %.4f) y este lienzo es %dx%d "
                                 "(ratio %.4f): no se corresponden, no puedo encajarlos."
                                 % (gw, gh, gw / gh, cw, ch, cw / ch))
            print("  el relleno generado entra a %dx%d -> se lleva a %dx%d (lanczos)" % (gw, gh, cw, ch))
            gen = cv2.resize(gen, (cw, ch), interpolation=cv2.INTER_LANCZOS4)
        lienzo = gen.copy()
        lienzo[y_off:y_off + h, x_off:x_off + w] = placa
        hueco = np.ones((ch, cw), dtype=bool)
        hueco[y_off:y_off + h, x_off:x_off + w] = False
        print("  la placa nativa (%dx%d) se pega encima del relleno: sus píxeles no se tocan" % (w, h))
    else:
        lienzo, hueco = montar_lienzo(placa, cw, ch, x_off, y_off, a.relleno)
    p_exr = os.path.join(a.input, a.nombre + ".exr")
    p_mask = os.path.join(a.input, a.nombre + "_mascara.png")
    escribir_exr(p_exr, lienzo, chroma, a.compresion)
    escribir_mascara(p_mask, hueco)
    print("\nescritos:")
    print("  %s" % p_exr)
    print("  %s" % p_mask)

    back = leer_float(p_exr)
    dif = float(np.abs(back[y_off:y_off + h, x_off:x_off + w] - placa).max())
    print("  comprobación: %dx%d leído de vuelta · diferencia máxima con la placa %.7f"
          % (back.shape[1], back.shape[0], dif))
    print("\nEn ComfyUI: LoadImage(%s)  y  LoadImage(%s) -> ImageToMask (canal red)"
          % (a.nombre + ".exr", a.nombre + "_mascara.png"))


if __name__ == "__main__":
    main()
