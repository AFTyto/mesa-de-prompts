"""Re-ilumina un render de paquete a 4K con Nano Banana (Gemini), conservando todos los detalles del paquete.

Uso (desde la raiz del repo creative):
  python herramientas/imagen/relight_paquete_4k.py --imagen "trabajo/EMPAQUE_NUEVO/Cayena Pepper/image.png" \
      --salida "trabajo/EMPAQUE_NUEVO/Cayena Pepper/render_4k" --luces ventana,estudio [--producto "Selvia Cayenne Pepper"]
Genera <salida>/<luz>.png (9:16, 4K) y jobs.json. Clave GEMINI_API_KEY del .env (nunca se imprime).
Luego se comprueba el texto del paquete contra el original antes de dar nada por bueno.
"""
import argparse, json, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]
LUCES = {
 "ventana": "Change ONLY the lighting to a different, realistic one: soft late-afternoon golden daylight coming from a large window on the left, gentle warm highlights, long soft natural shadows falling to the right, subtle light falloff, natural contrast. Cooler, slightly desaturated shadows.",
 "estudio": "Change ONLY the lighting to a different, realistic one: professional studio product photography, large softbox key light from upper right plus a white bounce card, clean neutral-warm white balance, crisp controlled specular highlights on the glossy softgels and on the pouch film, soft contact shadows, slightly darker background gradient.",
}
BASE = ("Edit image 1, a product render. Keep the pouch IDENTICAL in design: same shape, same colors, same Selvia logo, same headline 'Pimienta de Cayena', same subline, same three benefit lines with icons, same bottom row (60 Capsulas Blandas | 30 Porciones | Suplemento Alimenticio | Sin OGM), same chili illustration. Every letter must stay sharp, correctly spelled and legible, no text added or changed. Keep the same composition, camera angle, props (red and yellow chili peppers, glossy red softgels on the white marble) and background color. {luz} "
        "Photorealistic, ultra detailed 4K, true material detail on the matte-glossy pouch film, marble veining, softgel translucency. No watermark, no extra text, no overlays.")
a = argparse.ArgumentParser(); a.add_argument("--imagen", required=True); a.add_argument("--salida", required=True)
a.add_argument("--luces", default="ventana,estudio"); a = a.parse_args()
img = (R / a.imagen).resolve() if not Path(a.imagen).is_absolute() else Path(a.imagen)
out = (R / a.salida) if not Path(a.salida).is_absolute() else Path(a.salida); out.mkdir(parents=True, exist_ok=True)
jobs = [{"key": f"relight_{l}", "kind": "image", "out": str(out / f"{l}.png"), "prompt": BASE.format(luz=LUCES[l]), "refs": [str(img)], "aspect_ratio": "9:16", "image_size": "4K"} for l in a.luces.split(",")]
jf = out / "jobs.json"; jf.write_text(json.dumps({"jobs": jobs}, ensure_ascii=False, indent=1), encoding="utf-8")
subprocess.run([sys.executable, str(R / ".claude/skills/drama-ad-machine/scripts/gemini_run.py"), "--jobs", str(jf)], check=True)
