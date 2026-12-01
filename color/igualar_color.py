"""Igualar el COLOR de las imagenes generadas de un video con el de la referencia (el original), por escena y por plano. PASO FIJO de todos
los videos (regla de Anton, 18 nov 2026): al terminar las imagenes de escenas, el color se iguala entre planos y cada plano recibe un
arreglo similar al de su fotograma original.

Pipeline (version 2; sale de los scripts de V462 y se mide con medir_color.py):
  1. FUNCION DE ESCENA: una sola transformacion de color por escena (todas las imagenes de la escena reciben la misma), ajustada entre el conjunto
     de imagenes generadas y el de fotogramas de referencia de esa escena. --modo curvas (por canal Lab) o --modo transporte (3D, copia mejor la paleta).
  2. PIEL PROTEGIDA: el tono de piel casi no cambia (los personajes generados no tienen el tono de los actores del original); la luminosidad si.
  3. RESIDUO POR PLANO: desplazamiento hacia SU fotograma de referencia (luminosidad y color medio sin piel). Por defecto 1.0 y siempre: es lo que
     quita los saltos de color entre planos consecutivos.
  4. RODILLA: si el ajuste quema luces, se comprimen (solo imagenes).
  Todo (1-3) es una funcion de color pura, asi que con --lut se exporta una LUT 3D .cube por plano y por escena para aplicar a los CLIPS de
  video (ffmpeg -vf lut3d=file.cube) o en Premiere (Lumetri > Look / Creative > LUT).
No toca contornos, no afila, no mete grano.

uso (desde la carpeta del proyecto):
  python igualar_color.py --generadas DIR --referencias DIR --escenas escenas.json [--salida color] [--sufijo-ref ""] [opciones]
  escenas.json = {"ESCENA": ["id1","id2",...]}  (DIR/id.png y REF/id<sufijo>.png; para un clon: escenas_desde_mapa.py MAPA_PLANOS.json > escenas.json)
opciones: --modo curvas|transporte  --residuo 1.0  --sin-residuo  --piel 0.75  --max-croma 10  --fuerza 1.0  --sin-rodilla  --solo ESCENA  --hoja  --lut
Salida: <proyecto>/_salidas/<salida>/<ESCENA>/<id>.png (+ <id>.cube con --lut), <ESCENA>_escena.cube, informe.json, <ESCENA>_hoja.png con --hoja."""
import argparse, json, os, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_comun"))
from pbb import salida
import numpy as np
from PIL import Image, ImageDraw
from skimage import color
import color_nucleo as cn

ap = argparse.ArgumentParser()
ap.add_argument("--generadas", required=True)
ap.add_argument("--referencias", required=True)
ap.add_argument("--escenas", required=True)
ap.add_argument("--salida", default="color")
ap.add_argument("--sufijo-ref", default="")
ap.add_argument("--modo", choices=["curvas", "transporte"], default="transporte")
ap.add_argument("--fuerza", type=float, default=1.0)
ap.add_argument("--piel", type=float, default=0.75)
ap.add_argument("--max-croma", type=float, default=10.0)
ap.add_argument("--residuo", type=float, default=1.0)
ap.add_argument("--sin-residuo", action="store_true")
ap.add_argument("--sin-rodilla", action="store_true")
ap.add_argument("--iter", type=int, default=14)
ap.add_argument("--solo")
ap.add_argument("--hoja", action="store_true")
ap.add_argument("--lut", action="store_true")
A = ap.parse_args()


def ruta(d, i, suf=""):
    for ext in (".png", ".jpg", ".jpeg"):
        p = os.path.join(d, i + suf + ext)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"no existe {os.path.join(d, i + suf)}.png/.jpg")


def cargar(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.float32) / 255.0


def hoja(esc, filas, out):
    W, H = 150, 266
    sh = Image.new("RGB", (3 * (W + 10), len(filas) * (H + 14)), "white")
    d = ImageDraw.Draw(sh)
    for r, (i, ref, gen, cor) in enumerate(filas):
        d.text((2, r * (H + 14)), f"{esc} {i}: referencia | generada | corregida", fill="red")
        for k, im in enumerate((ref, gen, cor)):
            sh.paste(Image.fromarray((im * 255 + 0.5).astype(np.uint8)).resize((W, H)), (k * (W + 10), r * (H + 14) + 13))
    sh.save(out)


escenas = json.load(open(A.escenas, encoding="utf-8"))
raiz = salida(A.salida)
informe = {}
for esc, ids in escenas.items():
    if A.solo and esc != A.solo:
        continue
    t0 = time.time()
    print(f"== {esc}: {len(ids)} planos")
    gens = {i: cargar(ruta(A.generadas, i)) for i in ids}
    refs = {i: cargar(ruta(A.referencias, i, A.sufijo_ref)) for i in ids}
    f = cn.ajustar_escena(list(gens.values()), list(refs.values()), A.modo, A.piel, A.max_croma, A.fuerza, A.iter)
    carpeta = raiz / esc
    carpeta.mkdir(parents=True, exist_ok=True)
    if A.lut:
        cn.exportar_cube(cn.lut_desde(f), raiz / f"{esc}_escena.cube", f"{esc} escena")
    filas = []
    for i in ids:
        pre = gens[i]
        d = None if A.sin_residuo else cn.residuo(f, pre, refs[i])
        lut = cn.lut_desde(f, d, A.residuo, A.piel)
        cur = cn.aplicar_lut(pre, lut)
        q = False
        if not A.sin_rodilla:
            cur, q = cn.rodilla(cur, pre)
        Image.fromarray((cur * 255 + 0.5).astype(np.uint8)).save(carpeta / f"{i}.png")
        if A.lut:
            cn.exportar_cube(lut, carpeta / f"{i}.cube", f"{esc} {i}")
        m_pre = cn.medias(color.rgb2lab(cn.pequena(pre, 256)))
        m_cur = cn.medias(color.rgb2lab(cn.pequena(cur, 256)))
        m_ref = cn.medias(color.rgb2lab(cn.pequena(refs[i], 256)))
        informe.setdefault(esc, {})[i] = dict(dist_antes=round(float(np.linalg.norm(m_ref - m_pre)), 2), dist_despues=round(float(np.linalg.norm(m_ref - m_cur)), 2),
                                              rodilla=q, residuo=None if d is None else [round(float(x), 1) for x in d])
        r = informe[esc][i]
        print(f"  {i}: distancia a la referencia {r['dist_antes']} -> {r['dist_despues']}" + (" | rodilla" if q else ""))
        if A.hoja and len(filas) < 12:
            filas.append((i, cn.pequena(refs[i], 150), cn.pequena(pre, 150), cn.pequena(cur, 150)))
    if A.hoja:
        hoja(esc, filas, raiz / f"{esc}_hoja.png")
    print(f"   ({time.time() - t0:.0f} s)")
json.dump(informe, open(raiz / "informe.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("salida en", raiz)
