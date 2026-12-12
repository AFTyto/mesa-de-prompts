r"""Mesa de prompts - hojas de contacto original | resultado para revisar un lote de imagenes de golpe.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\hoja_resultados.py --spec spec_lote1.json --out TOMAS/hojas_lote1 [--por-hoja 6]
Para cada entrada del spec cuyo fichero de salida existe, pega el primer ref (el original, volteado si procede) a la izquierda
y el resultado a la derecha, con el nombre de la toma. Escribe <out>_<k>.jpg.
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

from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("--spec", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--por-hoja", type=int, default=6)
ap.add_argument("--ancho", type=int, default=300)
a = ap.parse_args()
spec = json.load(open(a.spec, encoding="utf-8"))
W = a.ancho
H = int(W * 16 / 9)
pares = []
for s in spec:
    if pathlib.Path(s["out"]).exists():
        pares.append((s["id"][2:], Image.open(s["refs"][0]).convert("RGB"), Image.open(s["out"]).convert("RGB")))
cols = 3
for k in range(0, len(pares), a.por_hoja):
    grupo = pares[k:k + a.por_hoja]
    filas = (len(grupo) + cols - 1) // cols
    hoja = Image.new("RGB", (cols * (2 * W + 14) + 8, filas * (H + 30) + 8), "white")
    d = ImageDraw.Draw(hoja)
    for n, (t, o, r) in enumerate(grupo):
        x = 8 + (n % cols) * (2 * W + 14)
        y = 8 + (n // cols) * (H + 30)
        d.text((x, y + 4), t, fill="black")
        hoja.paste(o.resize((W, H)), (x, y + 22))
        hoja.paste(r.resize((W, H)), (x + W + 4, y + 22))
    out = f"{a.out}_{k // a.por_hoja + 1}.jpg"
    pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
    hoja.save(out, quality=90)
    print(out)
