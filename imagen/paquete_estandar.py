r"""RECETA ESTANDAR del paquete de Selvia en una toma (la de V611, aprobada casi siempre a la primera): UNA pasada de Nano Banana 2.1 que SUSTITUYE
en el mismo sitio el envase de la competencia por el paquete de Selvia, con la misma orientacion y perspectiva, el tamano real (15 x 25 cm), el enfoque,
la luz y el grano de lo que esta a su misma distancia. No se quita y se pone en otro lado: eso rompe la escala y da aspecto de pegatina.

Uso (desde el proyecto, con el frame del swap aprobado):
    python <repo>\herramientas\imagen\paquete_estandar.py --frame TOMAS/SWAP/T26_swap_v2.png --out TOMAS/PAQUETE/T26_paq_v1.png \
        --desc "bote de Sabel (Black Seed Oil) que sostiene en alto con la mano derecha, junto a su cara" [--color-ref ruta] [--mano "la mano lleva guante rosa"]
    luego: python <repo>\.claude\skills\drama-ad-machine\scripts\gemini_run.py --jobs jobs_paquete.json
Refs fijas (imagen 2 y 3): trabajo/videos/V565/ENV/paquete_selvia.png y trabajo/EMPAQUE_NUEVO/Packagae-etiquete.jpg. Imagen 4 opcional: un paquete ya aprobado de la misma escena (color y luz).
ANTES DE ENSEÑAR: escala (alto del paquete ~ alto de una cabeza; mas grande = mal), volumen/sombras (no pegatina), mano que agarra, texto grande legible.
Todo intento, bueno o malo, se registra en la mesa.
"""
import argparse, json, pathlib
ap = argparse.ArgumentParser()
ap.add_argument("--frame", required=True); ap.add_argument("--out", required=True); ap.add_argument("--desc", required=True)
ap.add_argument("--color-ref"); ap.add_argument("--mano", default=""); ap.add_argument("--jobs", default="jobs_paquete.json"); ap.add_argument("--key", default="paquete")
a = ap.parse_args()
HERE = pathlib.Path(__file__).resolve().parent; REPO = HERE.parents[1]
P = pathlib.Path.cwd().as_posix()
t = (HERE / "paquete_estandar_prompt.txt").read_text(encoding="utf-8").replace("{DESC}", a.desc)
if a.mano: t += " " + a.mano
refs = [f"{P}/{a.frame}", f"{REPO.as_posix()}/trabajo/videos/V565/ENV/paquete_selvia.png", f"{REPO.as_posix()}/trabajo/EMPAQUE_NUEVO/Packagae-etiquete.jpg"]
if a.color_ref:
    refs.append(f"{P}/{a.color_ref}")
    t += " CONTROL DE COLOR Y BRILLO (obligatorio): el paquete debe tener exactamente el mismo color, brillo, contraste y saturacion que el paquete de la imagen 4, ya aprobado en esta escena; copia solo su color y luz, no su posicion."
json.dump({"jobs": [{"key": a.key, "kind": "image", "out": f"{P}/{a.out}", "prompt": t, "refs": refs, "aspect_ratio": "9:16", "image_size": "2K"}]}, open(a.jobs, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("jobs ->", a.jobs)
