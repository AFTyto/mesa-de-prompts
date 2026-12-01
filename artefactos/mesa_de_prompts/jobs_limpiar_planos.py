r"""Mesa de prompts - arma un jobs.json de gemini_run.py para LIMPIAR el primer fotograma de cada plano
(quitar subtitulos, rotulos y etiquetas quemadas) con Nano Banana 2.1.

Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json y STILLS/inicios/T<nn>.png):
    python <repo>\herramientas\artefactos\mesa_de_prompts\jobs_limpiar_planos.py [--solo 1 2 5] [--v 1] [--prompt "..."]
    cd <repo> ; python .claude\skills\drama-ad-machine\scripts\gemini_run.py --jobs trabajo\videos\<Vxx>\jobs_limpios.json
Salida: TOMAS/LIMPIOS/T<nn>_limpio_v<v>.png. Las rutas del jobs son relativas a la raiz del repo (donde esta .env).
"""
import argparse
import json
import pathlib

PROMPT = ("Elimina de la imagen todos los textos superpuestos: el subtítulo blanco de la parte inferior, el rótulo rojo "
          "«STOCK LEFT» con su número, y las etiquetas amarilla y verde de oferta de la parte superior. Reconstruye con naturalidad "
          "lo que había detrás de cada texto. No cambies nada más: mismas personas, misma expresión, misma luz, mismo encuadre y "
          "mismos objetos, incluidos los logotipos de la ropa y del paquete.")

ap = argparse.ArgumentParser()
ap.add_argument("--solo", nargs="*", type=int)
ap.add_argument("--v", type=int, default=1)
ap.add_argument("--prompt", default=PROMPT)
ap.add_argument("--salida", default="jobs_limpios.json")
ap.add_argument("--entrada", default="STILLS/inicios/T{n:02d}.png", help="fotograma de entrada de cada plano (admite {n})")
ap.add_argument("--destino", default="TOMAS/LIMPIOS/T{n:02d}_limpio_v{v}.png", help="salida (admite {n} y {v})")
ap.add_argument("--clave", default="limpio", help="prefijo de la clave del job")
ap.add_argument("--ref-extra", nargs="*", default=[], help="referencias extra (relativas a la raiz del repo), tras el fotograma")
ap.add_argument("--prompt-archivo", help="lee el prompt de este .txt (UTF-8) en vez de --prompt")
a = ap.parse_args()
if a.prompt_archivo:
    a.prompt = pathlib.Path(a.prompt_archivo).read_text(encoding="utf-8").strip()

aqui = pathlib.Path.cwd().resolve()
raiz = next(p for p in [aqui, *aqui.parents] if (p / ".env").exists())
rel = aqui.relative_to(raiz).as_posix()
n = len(json.load(open("cortes_premiere.json", encoding="utf-8"))["inicios"])
jobs = []
for i in range(1, n + 1):
    if a.solo and i not in a.solo:
        continue
    jobs.append({"key": f"{a.clave}_T{i:02d}_v{a.v}", "kind": "image", "out": f"{rel}/" + a.destino.format(n=i, v=a.v),
                 "prompt": a.prompt, "refs": [f"{rel}/" + a.entrada.format(n=i, v=a.v), *[r.format(n=i, v=a.v) for r in a.ref_extra]],
                 "aspect_ratio": "9:16", "image_size": "2K"})
pathlib.Path(a.salida).write_text(json.dumps({"jobs": jobs}, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(jobs), "jobs ->", a.salida)
