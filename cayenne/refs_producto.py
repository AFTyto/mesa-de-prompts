"""Prepara las referencias de producto de Cayenne para la mesa de un proyecto.

Copia las referencias del paquete (trabajo/EMPAQUE_NUEVO/Cayena Pepper) y la capsula de la guia visual
a _mesa_local/media/ref/ del proyecto, rebajadas a un maximo de 2048 px de lado largo (pesan menos y
Nano Banana las lee igual). Deja ademas una tira de comprobacion en D:\\TEMP\\opencode.

Uso: python herramientas/cayenne/refs_producto.py <carpeta_del_proyecto> [--solo frente mano capsula]
Ej: python ../../../../herramientas/cayenne/refs_producto.py . desde trabajo/videos/cayenne/V28/
"""
import argparse
import pathlib
import shutil

import cv2

EMP = pathlib.Path(r"I:\Project Brand Builders\creative\trabajo\EMPAQUE_NUEVO\Cayena Pepper")
CAPS = pathlib.Path(r"I:\Project Brand Builders\creative\trabajo\biblioteca\cayenne\referencias_visuales\23_capsula_blanda_aguacate.jpg")
FUENTE = {
    "frente": EMP / "estudio.png",
    "mano": EMP / "Cayenne_mano_1_frente_4K.png",
    "mano_cerca": EMP / "Cayenne_mano_3_cerca_4K.png",
    "ventana": EMP / "ventana_r1.png",
    "capsula": CAPS,
}
MAXLADO = 2048

ap = argparse.ArgumentParser()
ap.add_argument("proyecto", help="carpeta del proyecto de vídeo")
ap.add_argument("--solo", nargs="*", default=["frente", "mano", "capsula"])
ap.add_argument("--tira", default=r"D:\TEMP\opencode\refs_producto_v28.jpg")
a = ap.parse_args()

ref_dir = pathlib.Path(a.proyecto) / "_mesa_local" / "media" / "ref"
ref_dir.mkdir(parents=True, exist_ok=True)
paneles = []
for k in a.solo:
    src = FUENTE[k]
    if not src.is_file():
        print("NO EXISTE la fuente de", k, src)
        continue
    im = cv2.imread(str(src))
    if im is None:
        print("no lee", src)
        continue
    h, w = im.shape[:2]
    f = min(1.0, MAXLADO / max(h, w))
    if f < 1:
        im = cv2.resize(im, (int(w * f), int(h * f)), interpolation=cv2.INTER_AREA)
    if k == "capsula":  # recorta solo las capsulas: sin aguacate ni chile, que no van en el swap
        h, w = im.shape[:2]
        im = im[int(h * 0.42):h, int(w * 0.36):int(w * 0.99)]
    out = ref_dir / ("paquete_cayenne_%s.png" % k)
    cv2.imwrite(str(out), im)
    paneles.append((k, out.name, im.shape[1], im.shape[0], out.stat().st_size))
    print("ref lista:", out, im.shape[1], "x", im.shape[0], out.stat().st_size // 1024, "KB")

# tira de comprobacion para verlo a ojo
from PIL import Image, ImageDraw

CW = 340
minis = []
for k, name, w, h, size in paneles:
    im = cv2.imread(str(ref_dir / name))
    nw = CW
    nh = int(im.shape[0] * nw / im.shape[1])
    minis.append((name, cv2.resize(im, (nw, nh)), nw, nh))
H = max(m[3] for m in minis)
sheet = Image.new("RGB", (len(minis) * (CW + 10) + 12, H + 30), (10, 10, 10))
dr = ImageDraw.Draw(sheet)
for i, (name, im, nw, nh) in enumerate(minis):
    pil = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
    x = 6 + i * (CW + 10)
    sheet.paste(pil, (x, 6))
    dr.text((x + 2, H + 8), name, fill=(255, 255, 0))
sheet.save(a.tira, quality=92)
print("tira:", a.tira)
