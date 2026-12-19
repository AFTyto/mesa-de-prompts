"""Paquete de Cayenne (o el que se pase) EN LA MANO frente a una caja de carton, estilo foto de movil, en varias
perspectivas y tamanos, a 4K 9:16. Parte del render frontal del paquete (recortado) como unica referencia.

Uso (desde la raiz del repo creative):
  python herramientas/imagen/paquete_en_mano.py --pack "trabajo/EMPAQUE_NUEVO/Cayena Pepper/image.png" \
      --caja 380,755,1295,2175 --salida "trabajo/EMPAQUE_NUEVO/Cayena Pepper/en_mano" [--vistas frente,tres_cuartos,cerca,lejos]
--caja = x0,y0,x1,y1 del paquete dentro de la imagen (px). Clave GEMINI_API_KEY del .env. No hay cara trasera: no se inventan vistas de espalda.
"""
import argparse, json, subprocess, sys
from pathlib import Path
from PIL import Image
R = Path(__file__).resolve().parents[2]
TXT = ("Pouch text must stay exactly: logo 'Selvia.', headline 'Pimienta de Cayena', subline 'Fórmula en cápsula blanda con 10 botánicos de apoyo', "
       "'Apoya la salud cardiovascular', 'Apoya los niveles de energía', 'Apoya la inmunidad', '60 Cápsulas Blandas', '30 Porciones', 'Suplemento Alimenticio', 'Sin OGM'.")
BASE = ("Image 1 is the exact product: a red stand-up pouch with a zip top. Create a realistic, unretouched smartphone photo (vertical 9:16, slightly imperfect, natural indoor light) of a real person's hand holding THIS pouch "
        "in front of an open brown cardboard shipping box (corrugated flaps, warm beige-brown tones, soft shadow of the hand on the cardboard). Same style as a customer unboxing photo. "
        "The pouch design, colors, illustration and every word must match image 1 exactly, flat unchanged print with only natural light and film reflections on it; ignore the chili peppers and capsules lying around in image 1, they are not part of the pouch. "
        + TXT + " Pouch and hand in sharp focus, background cardboard slightly softer. No extra text, no watermark, no other products. {vista}")
VISTAS = {
 "frente": "Left hand holding the pouch from the left side, thumb resting on the front edge, pouch facing the camera straight on, upright, filling about 60% of the frame width, centered a bit above the middle.",
 "tres_cuartos": "Right hand holding the pouch at the right side, the pouch turned about 25 degrees toward the left so the front is still fully readable and the right edge of the bag recedes, slightly tilted, fills about 60% of the frame width.",
 "cerca": "Close shot: the pouch is held close to the camera and fills about 85% of the frame width, fingers wrapped around the lower sides, slight wide-angle perspective, box blurred behind.",
 "lejos": "Wider shot: arm extended, the pouch is smaller (about 35% of the frame width) so the hand, forearm and a large part of the open cardboard box are visible, showing real-life size.",
}
a = argparse.ArgumentParser(); a.add_argument("--pack", required=True); a.add_argument("--caja", required=True)
a.add_argument("--salida", required=True); a.add_argument("--vistas", default=",".join(VISTAS)); a.add_argument("--sufijo", default="")
a = a.parse_args()
out = R / a.salida; out.mkdir(parents=True, exist_ok=True)
x0, y0, x1, y1 = map(int, a.caja.split(","))
ref = out / "_ref_paquete.png"; Image.open(R / a.pack).convert("RGB").crop((x0, y0, x1, y1)).save(ref)
jobs = [{"key": f"mano_{v}{a.sufijo}", "kind": "image", "out": str(out / f"mano_{v}{a.sufijo}.png"), "prompt": BASE.format(vista=VISTAS[v]), "refs": [str(ref)], "aspect_ratio": "9:16", "image_size": "4K"} for v in a.vistas.split(",")]
jf = out / f"jobs{a.sufijo}.json"; jf.write_text(json.dumps({"jobs": jobs}, ensure_ascii=False, indent=1), encoding="utf-8")
subprocess.run([sys.executable, str(R / ".claude/skills/drama-ad-machine/scripts/gemini_run.py"), "--jobs", str(jf)], check=True)
