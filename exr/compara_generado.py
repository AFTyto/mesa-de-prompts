"""Compara lo que salió de ComfyUI con la entrada del lienzo: cuánto tocó de la placa (no debería tocar
nada), cómo quedó el relleno y dónde está la costura. Sirve para saber QUÉ está fallando antes de tocar
parámetros, en vez de adivinar.

Uso:
  python herramientas/exr/compara_generado.py <lienzo.exr> <lienzo_mascara.png> <generado.exr> [más generados...]

  <lienzo.exr>        el archivo que entró al nodo LoadImage (montado con placa_a_comfy.py)
  <mascara.png>       su máscara (blanco = lo que había que generar)
  <generado.exr>      el EXR que escribió SaveImageAdvanced; se pueden pasar varios y los compara todos

Qué imprime, por generado:
  · PLACA  → % de píxeles tocados y diferencia media/máxima. Con Postsampling debe salir 0,0 % / 0,0000;
             si sale distinto, el flujo está tocando lo que no debe (máscara mal, o Postsampling sin pegar).
  · RELLENO→ media/máximo del área generada. Si es ~igual que la entrada (negro puro) el modelo NO generó
             nada: faltan pasos. Si es mucho más brillante que la placa, está inventando de más.
  · COSTURA → salto medio de brillo entre el borde de dentro de la placa y el de fuera del relleno, de la
             entrada y del generado: si el del generado es mayor, la junta se va a ver.
Escribe un preview PNG de cada generado (los navegadores no ven EXR) junto a los argumentos.
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "_libs"))
from placa_a_comfy import leer_float  # noqa: E402


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    lienzo, p_mask, generados = sys.argv[1], sys.argv[2], sys.argv[3:]

    ent = leer_float(lienzo)
    m = cv2.imread(p_mask, cv2.IMREAD_GRAYSCALE)
    if m is None:
        raise SystemExit("no leí la máscara: %s" % p_mask)
    if m.shape[:2] != ent.shape[:2]:
        m = cv2.resize(m, (ent.shape[1], ent.shape[0]), interpolation=cv2.INTER_NEAREST)
    generar = m > 127
    placa = ~generar
    print("%s %s · hay que generar %.1f%% del cuadro" % (lienzo, str(ent.shape), 100.0 * generar.mean()))
    print("   entrada  placa min %.4f max %.4f media %.4f · relleno media %.4f"
          % (ent[placa].min(), ent[placa].max(), ent[placa].mean(), ent[generar].mean()))

    def costura(img):
        dentro = cv2.erode(placa.astype(np.uint8), np.ones((9, 9), np.uint8)) == 1
        fuera = (cv2.dilate(placa.astype(np.uint8), np.ones((9, 9), np.uint8)) == 1) & generar
        return float(np.abs(img[dentro].mean(0) - img[fuera].mean(0)).max())

    c0 = costura(ent)
    for path in generados:
        g = leer_float(path)
        print("\n=== %s  %s" % (path, str(g.shape)))
        if g.shape[:2] != ent.shape[:2]:
            print("   tamaño distinto: no se puede comparar píxel a píxel")
            continue
        d = np.abs(g - ent).max(-1)
        tocado = 100.0 * (d[placa] > 0.01).mean()
        print("   PLACA    tocado %.1f%% · diferencia media %.4f max %.4f   (%s)"
              % (tocado, d[placa].mean(), d[placa].max(),
                 "intacta" if tocado < 0.1 else "TOCADA: revisa la máscara / Postsampling"))
        print("   RELLENO  generado min %.4f max %.4f media %.4f   (%s)"
              % (g[generar].min(), g[generar].max(), g[generar].mean(),
                 "no generó nada: faltan pasos" if g[generar].max() < 0.02 else
                 "más brillante que la placa: inventa de más"
                 if g[generar].mean() > 2 * max(ent[placa].mean(), 1e-4) else "en rango"))
        print("   COSTURA  entrada %.4f · generado %.4f   (%s)"
              % (c0, costura(g), "sin cambio" if abs(costura(g) - c0) < 0.02 else "cambiada"))
        out = os.path.splitext(path)[0] + "_preview.png"
        v = np.clip(g, 0.0, 1.0)
        h, w = v.shape[:2]
        ancho = 560
        cv2.imwrite(out, (cv2.resize(v, (ancho, int(round(h * ancho / w))), interpolation=cv2.INTER_LANCZOS4)
                         * 255 + 0.5).astype(np.uint8)[..., ::-1])
        print("   preview: %s" % out)


if __name__ == "__main__":
    main()
