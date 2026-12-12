"""FLUX 3 Image Klein (base INT8) por la API de ComfyUI local: edicion con referencias y cajas de posicion.

Uso (python_embeded de ComfyUI, con ComfyUI abierto en 127.0.0.1:8188):
  python klein3_editar_frame.py --imagen REF0.png [REF1.png ...] --prompt "... <ref_image_0> ... <obj_1> ..."
      --cajas '[{"desc":"...","bbox":[ymin,xmin,ymax,xmax]}]' --w 896 --h 1600 --pasos 30 --semilla 1 --salida SALIDA.png

- Las referencias se citan en el prompt como <ref_image_0>, <ref_image_1>... y las cajas como <obj_1>, <obj_2>...
- bbox en rejilla 0-1000 con orden [ymin, xmin, ymax, xmax] (formato de CreateBoundingBoxes).
- Necesita flux3-image-klein-base-int8-convrot, qwen3vl_4b_int8_convrot (tipo flux3) y flux2-vae en los modelos de ComfyUI.
- Licencia FLUX Kommunity (gratis por debajo de 5 M USD de ingresos anuales; por encima decide DROP).
"""
import json, sys, time, shutil, hashlib, urllib.request, urllib.parse, os, argparse
B="http://127.0.0.1:8188"
IN=r"I:\IA LOCAL\ComfyUI\Comfy MAIN\ComfyUI\input"
ap=argparse.ArgumentParser()
ap.add_argument("--imagen",nargs="+",required=True)
ap.add_argument("--prompt",required=True)
ap.add_argument("--cajas",default="")   # JSON de [{"desc":..,"bbox":[ymin,xmin,ymax,xmax]}]
ap.add_argument("--w",type=int,default=896); ap.add_argument("--h",type=int,default=1600)
ap.add_argument("--semilla",type=int,default=1); ap.add_argument("--pasos",type=int,default=30)
ap.add_argument("--cfg",type=float,default=3.5); ap.add_argument("--mp",type=float,default=1.0)
ap.add_argument("--salida",required=True)
a=ap.parse_args()
prompt=a.prompt
if a.cajas:
    rows=[{"id":"obj_%d"%(i+1),"bbox":c["bbox"],"desc":c["desc"]} for i,c in enumerate(json.loads(a.cajas))]
    prompt=prompt.rstrip()+" "+json.dumps(rows,ensure_ascii=False)
names=[]
for p in a.imagen:
    n="claude_"+hashlib.md5(open(p,'rb').read()).hexdigest()[:8]+".png"
    shutil.copyfile(p,os.path.join(IN,n)); names.append(n)
g={"1":{"class_type":"UNETLoader","inputs":{"unet_name":"flux3-image-klein-base-int8-convrot.safetensors","weight_dtype":"default"}},
"2":{"class_type":"CLIPLoader","inputs":{"clip_name":"qwen3vl_4b_int8_convrot.safetensors","type":"flux3","device":"default"}},
"3":{"class_type":"VAELoader","inputs":{"vae_name":"flux2-vae.safetensors"}},
"5":{"class_type":"CLIPTextEncode","inputs":{"text":prompt,"clip":["2",0]}},
"6":{"class_type":"CLIPTextEncode","inputs":{"text":"","clip":["2",0]}},
"8":{"class_type":"VAEDecode","inputs":{"samples":["9",0],"vae":["3",0]}},
"10":{"class_type":"SaveImage","inputs":{"images":["8",0],"filename_prefix":"claude_klein3"}}}
ri={"positive":["5",0],"negative":["6",0],"vae":["3",0],"resolution":"resize","resolution.megapixels":a.mp}
for i,n in enumerate(names):
    g["L%d"%i]={"class_type":"LoadImage","inputs":{"image":n}}
    ri["images.image%d"%i]=["L%d"%i,0]
g["7"]={"class_type":"ReferenceMultiLatent","inputs":ri}
# lienzo de salida propio (w x h) en vez del de la referencia
g["11"]={"class_type":"EmptyFlux2LatentImage","inputs":{"width":a.w,"height":a.h,"batch_size":1}}
g["9"]={"class_type":"KSampler","inputs":{"model":["1",0],"positive":["7",0],"negative":["7",1],"latent_image":["11",0],"seed":a.semilla,"steps":a.pasos,"cfg":a.cfg,"sampler_name":"euler","scheduler":"simple","denoise":1.0}}
req=urllib.request.Request(B+"/prompt",data=json.dumps({"prompt":g}).encode(),headers={"Content-Type":"application/json"})
try: pid=json.load(urllib.request.urlopen(req))["prompt_id"]
except urllib.error.HTTPError as e: print("ERROR",e.read().decode()[:1800]); sys.exit(1)
t0=time.time()
while True:
    h=json.load(urllib.request.urlopen(B+"/history/"+pid))
    if pid in h and h[pid].get("status",{}).get("completed") is not None: break
    time.sleep(3)
    if time.time()-t0>1500: print("TIMEOUT"); sys.exit(2)
r=h[pid]
if r["status"].get("status_str")!="success":
    print("FALLO",json.dumps(r["status"].get("messages",[])[-2:])[:1500]); sys.exit(3)
im=r["outputs"]["10"]["images"][0]
d=urllib.request.urlopen(B+"/view?"+urllib.parse.urlencode({"filename":im["filename"],"subfolder":im["subfolder"],"type":im["type"]})).read()
open(a.salida,"wb").write(d); print("OK %.0fs -> %s"%(time.time()-t0,a.salida), "| prompt final:",prompt[:300])
