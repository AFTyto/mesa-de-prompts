"""Edita un fotograma con Flux 2 Klein 9B (fp8) en el ComfyUI local, sin abrir la interfaz.

Es el flujo "1a Image Edit" de Anton en formato API: una imagen de referencia + un prompt de
edición (por ejemplo, quitar personajes). La salida se guarda en la carpeta que se indique y
también queda en ComfyUI/output con el prefijo "claude_klein".

Uso (con el Python de ComfyUI, y ComfyUI ya arrancado en 127.0.0.1:8188):

    python klein_editar_frame.py --imagen T04.png --salida T04_limpio.png \
        --prompt "Remove both people ..." [--semilla 1] [--megapixeles 2.0] [--pasos 6] \
        [--lora Flux2-Klein-9B-consistency-V2.safetensors:0.8]

Klein 9B es de uso NO comercial: solo para pruebas de flujo, no para anuncios sin permiso de DROP.
No guarda claves ni toca los ficheros de entrada de Anton: sube una copia con prefijo "claude_".
"""
import argparse
import hashlib
import json
import shutil
import sys
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

HOST = "http://127.0.0.1:8188"


def subir(imagen: Path) -> str:
    """Sube una copia a ComfyUI/input con un nombre propio (no pisa nada de Anton)."""
    datos = imagen.read_bytes()
    nombre = f"claude_{imagen.stem}_{hashlib.md5(datos).hexdigest()[:8]}.png"
    borde = uuid.uuid4().hex
    cuerpo = b""
    for k, v in (("overwrite", "true"), ("type", "input")):
        cuerpo += (f'--{borde}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n').encode()
    cuerpo += (f'--{borde}\r\nContent-Disposition: form-data; name="image"; filename="{nombre}"\r\n'
               f'Content-Type: image/png\r\n\r\n').encode() + datos + f"\r\n--{borde}--\r\n".encode()
    req = urllib.request.Request(HOST + "/upload/image", data=cuerpo,
                                 headers={"Content-Type": f"multipart/form-data; boundary={borde}"})
    return json.load(urllib.request.urlopen(req, timeout=60))["name"]


def grafo(nombre_img, prompt, semilla, megapixeles, pasos, lora):
    g = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux-2-klein-9b-fp8.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_8b_fp8mixed.safetensors", "type": "flux2", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
        "4": {"class_type": "LoadImage", "inputs": {"image": nombre_img}},
        "5": {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": ["4", 0], "upscale_method": "lanczos", "megapixels": megapixeles, "resolution_steps": 16}},
        "6": {"class_type": "GetImageSize", "inputs": {"image": ["5", 0]}},
        "7": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": ["6", 0], "height": ["6", 1], "batch_size": 1}},
        "8": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": prompt}},
        "9": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["8", 0]}},
        "10": {"class_type": "VAEEncode", "inputs": {"pixels": ["5", 0], "vae": ["3", 0]}},
        "11": {"class_type": "ReferenceLatent", "inputs": {"conditioning": ["8", 0], "latent": ["10", 0]}},
        "12": {"class_type": "ReferenceLatent", "inputs": {"conditioning": ["9", 0], "latent": ["10", 0]}},
        "14": {"class_type": "VAEDecode", "inputs": {"samples": ["13", 0], "vae": ["3", 0]}},
        "15": {"class_type": "SaveImage", "inputs": {"images": ["14", 0], "filename_prefix": "claude_klein"}},
    }
    modelo = ["1", 0]
    if lora:
        nombre, fuerza = (lora.split(":") + ["1.0"])[:2]
        g["20"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": modelo, "lora_name": nombre, "strength_model": float(fuerza)}}
        modelo = ["20", 0]
    g["13"] = {"class_type": "KSampler", "inputs": {"model": modelo, "positive": ["11", 0], "negative": ["12", 0],
               "latent_image": ["7", 0], "seed": semilla, "steps": pasos, "cfg": 1.0,
               "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}}
    return g


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--imagen", required=True)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--salida", required=True, help="ruta del PNG final")
    ap.add_argument("--semilla", type=int, default=1)
    ap.add_argument("--megapixeles", type=float, default=2.0)
    ap.add_argument("--pasos", type=int, default=6)
    ap.add_argument("--lora", default="", help="nombre.safetensors:fuerza (opcional)")
    a = ap.parse_args()

    nombre = subir(Path(a.imagen))
    cid = uuid.uuid4().hex
    body = json.dumps({"prompt": grafo(nombre, a.prompt, a.semilla, a.megapixeles, a.pasos, a.lora), "client_id": cid}).encode()
    r = urllib.request.Request(HOST + "/prompt", data=body, headers={"Content-Type": "application/json"})
    try:
        pid = json.load(urllib.request.urlopen(r, timeout=60))["prompt_id"]
    except urllib.error.HTTPError as e:
        sys.exit("ComfyUI rechazó el grafo: " + e.read().decode()[:1500])
    t0 = time.time()
    while True:
        h = json.load(urllib.request.urlopen(f"{HOST}/history/{pid}", timeout=30))
        if pid in h and h[pid].get("status", {}).get("completed") is not None:
            break
        time.sleep(2)
        if time.time() - t0 > 900:
            sys.exit("Tiempo agotado esperando a ComfyUI")
    est = h[pid]["status"]
    if est.get("status_str") != "success":
        sys.exit("Falló: " + json.dumps(est.get("messages", [])[-1:], ensure_ascii=False)[:1500])
    img = next(o for nd in h[pid]["outputs"].values() for o in nd.get("images", []))
    q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img.get("subfolder", ""), "type": img["type"]})
    destino = Path(a.salida)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(urllib.request.urlopen(f"{HOST}/view?{q}", timeout=60).read())
    print(f"OK en {time.time()-t0:.0f}s -> {destino}  (semilla {a.semilla}, {a.pasos} pasos, {a.megapixeles} MP)")


if __name__ == "__main__":
    main()
