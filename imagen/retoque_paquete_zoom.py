r"""Retoque del paquete por zoom (V565 T46 y siguientes): el paquete ocupa poco del cuadro y NB 2.1 destroza su
texto pequeno; recortando solo la zona del paquete, NB lo rehace con mas resolucion efectiva y se pega de vuelta
con borde suave (todo lo demas queda intacto).

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\imagen\retoque_paquete_zoom.py crop  --img A.png --box X0 Y0 W H --paquete ENV/paquete_selvia.png --prompt-file p.txt --out-dir DIR --key K
        -> DIR/K_crop.png y DIR/K_jobs.json (3:4, 2K, refs: recorte + paquete). El recorte debe ser 3:4 (W:H = 3:4).
    (lanzar gemini_run.py --jobs DIR/K_jobs.json --env <.env>; produce DIR/K_crop_out.png)
    python <repo>\herramientas\imagen\retoque_paquete_zoom.py paste --img A.png --box X0 Y0 W H --crop-out DIR/K_crop_out.png --out B.png [--feather 28]

Los parametros de caja salen de mirar la imagen: el recuadro debe dejar unos 15 % de margen alrededor del paquete.
"""
import argparse
import json
import pathlib

from PIL import Image, ImageDraw, ImageFilter


def crop(a):
    x0, y0, w, h = a.box
    im = Image.open(a.img).convert("RGB")
    out = pathlib.Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cp = out / f"{a.key}_crop.png"
    im.crop((x0, y0, x0 + w, y0 + h)).save(cp)
    prompt = pathlib.Path(a.prompt_file).read_text(encoding="utf-8").strip()
    job = {"key": a.key + "_crop_out", "kind": "image", "out": str(out / f"{a.key}_crop_out.png").replace("\\", "/"),
           "prompt": prompt, "refs": [str(cp).replace("\\", "/"), a.paquete], "aspect_ratio": "3:4", "image_size": "2K"}
    (out / f"{a.key}_jobs.json").write_text(json.dumps({"jobs": [job]}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("crop", cp, im.size, "caja", a.box)


def paste(a):
    x0, y0, w, h = a.box
    im = Image.open(a.img).convert("RGB")
    nuevo = Image.open(a.crop_out).convert("RGB").resize((w, h), Image.LANCZOS)
    mask = Image.new("L", (w, h), 0)
    f = a.feather
    ImageDraw.Draw(mask).rectangle((f, f, w - f, h - f), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(f / 2))
    im.paste(nuevo, (x0, y0), mask)
    im.save(a.out)
    print("pegado", a.out)


ap = argparse.ArgumentParser()
sub = ap.add_subparsers(dest="cmd", required=True)
c = sub.add_parser("crop")
c.add_argument("--img", required=True)
c.add_argument("--box", type=int, nargs=4, required=True)
c.add_argument("--paquete", required=True)
c.add_argument("--prompt-file", required=True)
c.add_argument("--out-dir", required=True)
c.add_argument("--key", required=True)
p = sub.add_parser("paste")
p.add_argument("--img", required=True)
p.add_argument("--box", type=int, nargs=4, required=True)
p.add_argument("--crop-out", required=True)
p.add_argument("--out", required=True)
p.add_argument("--feather", type=int, default=28)
a = ap.parse_args()
{"crop": crop, "paste": paste}[a.cmd](a)
