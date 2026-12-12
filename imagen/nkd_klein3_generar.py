"""FLUX 3 Image Klein base con los nodos NKD reales (Presampling/Postsampling) por la API de ComfyUI local.

Uso (python_embeded de ComfyUI, con ComfyUI abierto en 127.0.0.1:8188):
  python nkd_klein3_generar.py especificacion.json SEMILLA salida.png

especificacion.json:
  {"refs": ["ref0.png", "ref1.png", ...],      # <ref_image_0>, <ref_image_1>...
   "caption": "prompt con <ref_image_0> y <id> de cada caja",
   "state": {"elements": [{"id": "puerta_1", "kind": "new", "ref": null, "desc": "...", "src": null,
                           "tgt": [arriba, izquierda, abajo, derecha]}]},   # rejilla 0-1000, sin fuente = kind "new"
   "mp": 1.4, "steps": 30,
   "mask": "mascara.png", "resize": false, "mask_expand": 16, "mask_blur": 8, "inpaint_blend": 0.3}   # opcional: inpainting (blanco = se rehace)

- Guia 3,5, euler, simple, formato 9:16 y 1,4 MP por defecto (ajustar en el codigo si hace falta otro formato).
- Necesita flux3-image-klein-base-int8-convrot, qwen3vl_4b_int8_convrot (tipo flux3) y flux2-vae.
- Inpainting de detalles: pasar "mask" y dejar "elements" VACIO (las cajas estorban en el prompt) con un prompt corto.
- Licencia FLUX Kommunity (gratis por debajo de 5 M USD de ingresos anuales; por encima decide DROP).
"""
import json,sys,time,shutil,urllib.request,urllib.parse,os
B="http://127.0.0.1:8188"
spec=json.load(open(sys.argv[1],encoding='utf-8')); seed=int(sys.argv[2]); out=sys.argv[3]
oi=json.load(urllib.request.urlopen(B+"/object_info",timeout=60))
def defaults(cls,over):
    o=oi[cls]; r={}
    for n,v in o['input']['required'].items():
        if n in over: r[n]=over[n]; continue
        t=v[0]; ex=v[1] if len(v)>1 else {}
        if 'default' in ex: r[n]=ex['default']
        elif isinstance(t,list): r[n]=t[0]
    return r
# Cajas con la proporcion real del objeto (leccion V786: cajas angostas deforman el paquete). Rejilla 0-1000 relativa a la imagen (9:16 por defecto).
_wh=spec.get("ancho_alto_imagen",9/16)
for _e in spec.get("state",{}).get("elements",[]):
    if _e.get("kind") not in ("move","new") or not _e.get("tgt"): continue
    _asp=_e.get("aspect") or (0.63 if "paquete" in (_e.get("desc","")+_e.get("id","")).lower() else None)
    if not _asp: continue
    _t,_l,_b,_r=_e["tgt"]; _real=((_r-_l)*_wh)/max(1,(_b-_t))
    if abs(_real/_asp-1)>0.3 and not spec.get("forzar_cajas"):
        print("ERROR caja %s: proporcion real ancho/alto %.2f, el objeto mide %.2f. Corrige la caja (paquete = %s) o pon forzar_cajas:true"%(_e.get("id"),_real,_asp,"unas 420 x 375 en la rejilla de una imagen 768x1376")); sys.exit(4)
refs=spec.get("refs") or [spec["ref"]]
imgs=[]
for r_ in refs:
    n_="claude_ref_"+os.path.basename(r_); shutil.copyfile(r_,os.path.join(r"I:\IA LOCAL\ComfyUI\Comfy MAIN\ComfyUI\input",n_)); imgs.append(n_)
img=imgs[0]
g={"1":{"class_type":"UNETLoader","inputs":{"unet_name":"flux3-image-klein-base-int8-convrot.safetensors","weight_dtype":"default"}},
   "2":{"class_type":"CLIPLoader","inputs":{"clip_name":"qwen3vl_4b_int8_convrot.safetensors","type":"flux3","device":"default"}},
   "3":{"class_type":"VAELoader","inputs":{"vae_name":"flux2-vae.safetensors"}},
   "4":{"class_type":"LoadImage","inputs":{"image":img}}}
p=defaults("NKDKleinPresampling",{"model_family":"Klein 3","positive":spec["caption"],"negative":"","boxes_json":json.dumps(spec["state"]),"resize":spec.get("resize",True),"aspect_ratio":"9:16 Vertical","megapixels":spec.get("mp",1.4),"pin_model":False})
p.update({"model":["1",0],"clip":["2",0],"vae":["3",0],"ref_images.ref_0":["4",0]})
for k_,n_ in enumerate(imgs[1:],1):
    g["4_%d"%k_]={"class_type":"LoadImage","inputs":{"image":n_}}; p["ref_images.ref_%d"%k_]=["4_%d"%k_,0]
if spec.get("mask"):
    mn="claude_mask_"+os.path.basename(spec["mask"]); shutil.copyfile(spec["mask"],os.path.join(r"I:\IA LOCAL\ComfyUI\Comfy MAIN\ComfyUI\input",mn))
    g["M"]={"class_type":"LoadImageMask","inputs":{"image":mn,"channel":"red"}}; p["mask"]=["M",0]
    p["inpaint_blend"]=spec.get("inpaint_blend",1.0); p["mask_expand"]=spec.get("mask_expand",20); p["mask_blur"]=spec.get("mask_blur",10)
g["5"]={"class_type":"NKDKleinPresampling","inputs":p}
g["6"]={"class_type":"KSampler","inputs":{"model":["5",0],"positive":["5",1],"negative":["5",2],"latent_image":["5",3],"seed":seed,"steps":spec.get("steps",30),"cfg":3.5,"sampler_name":"euler","scheduler":"simple","denoise":1.0}}
g["7"]={"class_type":"VAEDecode","inputs":{"samples":["6",0],"vae":["3",0]}}
q=defaults("NKDKleinPostsampling",{}); q.update({"image":["7",0],"bundle":["5",4]})
g["8"]={"class_type":"NKDKleinPostsampling","inputs":q}
g["9"]={"class_type":"SaveImage","inputs":{"images":["8",0],"filename_prefix":"claude_nkd_gen"}}
req=urllib.request.Request(B+"/prompt",data=json.dumps({"prompt":g}).encode(),headers={"Content-Type":"application/json"})
try: pid=json.load(urllib.request.urlopen(req))["prompt_id"]
except urllib.error.HTTPError as e: print("ERROR",e.read().decode()[:2500]); sys.exit(1)
t0=time.time()
while True:
    h=json.load(urllib.request.urlopen(B+"/history/"+pid))
    if pid in h and h[pid].get("status",{}).get("completed") is not None: break
    time.sleep(3)
    if time.time()-t0>2400: print("TIMEOUT"); sys.exit(2)
r=h[pid]
if r["status"].get("status_str")!="success": print("FALLO",json.dumps(r["status"].get("messages",[])[-2:])[:2500]); sys.exit(3)
im=r["outputs"]["9"]["images"][0]
open(out,"wb").write(urllib.request.urlopen(B+"/view?"+urllib.parse.urlencode({"filename":im["filename"],"subfolder":im["subfolder"],"type":im["type"]})).read())
print("OK %.0fs -> %s"%(time.time()-t0,out))
