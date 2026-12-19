r"""Paquete de CAYENNE PEPPER (Selvia) en un fotograma: UNA pasada de Nano Banana 2.1 que sustituye en el mismo sitio el envase/capsulas
de la competencia por el paquete rojo de Cayenne y capsulas ROJO INTENSO. Version de paquete_estandar.py con las referencias de Cayenne
(trabajo/EMPAQUE_NUEVO/Cayena Pepper/), NUNCA las del Selvia antiparasitario.

Uso (desde la carpeta del video, p. ej. trabajo/videos/cayenne/V8):
    python ../../../../herramientas/imagen/paquete_cayenne.py --frames REEMPLAZOS/frames --descs REEMPLAZOS/descs.json --out REEMPLAZOS/stills
      -> escribe REEMPLAZOS/jobs_stills.json (kind image, 9:16, 2K). Luego:
    python ../../../../.claude/skills/drama-ad-machine/scripts/gemini_run.py --preflight --jobs REEMPLAZOS/jobs_stills.json
    python ../../../../.claude/skills/drama-ad-machine/scripts/gemini_run.py --jobs REEMPLAZOS/jobs_stills.json
descs.json: {"55": "el pack de pie en el centro...", ...} (que hay que sustituir y donde). Frames: <frames>/<plano>.png (primer fotograma del plano).
Refs: imagen 1 = el fotograma; 2 = paquete + capsulas rojas (estudio.png); 3 = paquete en mano (escala real).
ANTES DE ENSENAR: escala, que no parezca pegatina, texto grande legible (Selvia. / Pimienta de Cayena), capsulas rojo intenso translucido, cero marca de la competencia.
"""
import argparse, json, pathlib
ap = argparse.ArgumentParser(); ap.add_argument("--frames", required=True); ap.add_argument("--descs", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--jobs", default="REEMPLAZOS/jobs_stills.json"); ap.add_argument("--refs", default="REEMPLAZOS/refs"); ap.add_argument("--prefix", default="V8_plano"); ap.add_argument("--size", default="2K")
a = ap.parse_args()
P = pathlib.Path.cwd(); descs = json.loads(pathlib.Path(a.descs).read_text(encoding="utf-8"))
T = ("Esta es una edición sobre la imagen 1, un fotograma de un anuncio de personajes esqueleto 3D estilo Pixar. Cambia SOLO el producto: {DESC} "
     "El paquete nuevo es la bolsa roja de Selvia de la imagen 2 (se leen «Selvia.» y «Pimienta de Cayena» en dorado, ilustraciones de chiles, «60 Cápsulas Blandas»); "
     "la imagen 3 solo muestra su tamaño real en una mano: es una bolsa de pie pequeña, no una caja. Las cápsulas son blandas, de color ROJO INTENSO translúcido y brillante, "
     "como las de la imagen 2. Mismo lugar, misma orientación, misma perspectiva y mismo tamaño en cuadro que lo que sustituye; si está sostenido, la mano o los dedos lo agarran igual que antes. "
     "No debe quedar ninguna marca, logo ni texto de la competencia (nada de Resilia, ajo, CoQ10 ni TESTOSTERONE). No cambies personajes, caras, miradas, gorra, órganos, pose, encuadre, fondo ni luz. "
     "INTEGRACIÓN (obligatoria): el producto nuevo debe verse realmente dentro de la escena, nunca como un sticker: misma profundidad de campo que lo que está a su misma distancia de la cámara "
     "(si el pack original estaba desenfocado, el nuevo igual de desenfocado; si estaba nítido, nítido), misma dirección, color y temperatura de luz, brillos y sombras suaves, sombra de contacto, mismo grano. "
     "No añadas letras ni rótulos propios.")
refs = [None, (P/a.refs/"cayenne_estudio_2k.png").as_posix(), (P/a.refs/"cayenne_mano_2k.png").as_posix()]
jobs = []
for k, d in descs.items():
    r = list(refs); r[0] = (P/a.frames/f"{k}.png").as_posix()
    jobs.append({"key": f"{a.prefix}{k}_still", "kind": "image", "out": (P/a.out/f"{a.prefix}{k}_still_v1.png").as_posix(), "prompt": T.replace("{DESC}", d),
                 "refs": r, "aspect_ratio": "9:16", "image_size": a.size})
pathlib.Path(a.jobs).write_text(json.dumps({"jobs": jobs}, ensure_ascii=False, indent=1), encoding="utf-8"); print(len(jobs), "jobs ->", a.jobs)
