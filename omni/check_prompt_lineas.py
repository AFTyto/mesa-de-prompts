"""Mesa de prompts - CHEQUEO DE LÍNEAS: que el prompt de cada toma diga exactamente las frases del guion.

Por qué existe: al escribir un prompt es fácil poner de memoria una variante de la línea en la sección `Voces`.
Las líneas que mandan están en `mapa_guion_cortes.json` (campo `frases[].nuestro`), y son las que la mesa siembra
en la tarjeta como `dialogo`. Este chequeo compara las dos cosas y saca las tarjetas donde el prompt dice otra cosa,
con la línea que falta y la que aparece en su lugar.

Lee:  `mapa_guion_cortes.json` y `_mesa_local/items/V_T*.json` del proyecto actual.
Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\\herramientas\\omni\\check_prompt_lineas.py            # todas las tarjetas
    python <repo>\\herramientas\\omni\\check_prompt_lineas.py T05 T09    # solo esas
    python <repo>\\herramientas\\omni\\check_prompt_lineas.py --campo prompt_final
Salida: por tarjeta, OK o las líneas del guion que NO están en el prompt + las frases entre comillas del prompt que
no están en el guion (variantes inventadas). No escribe nada en los ficheros.
"""
import argparse
import json
import pathlib
import re

ap = argparse.ArgumentParser()
ap.add_argument("tomas", nargs="*", help="T05 T09 ... (vacío = todas las tarjetas de vídeo)")
ap.add_argument("--campo", default="prompt_es", help="prompt_es (el borrador sembrado) o prompt_final")
a = ap.parse_args()

mapa = {c["corte"]: c for c in json.loads(pathlib.Path("mapa_guion_cortes.json").read_text(encoding="utf-8"))}


def norm(s):
    """Para comparar sin que estorben acentos, mayúsculas, puntos suspensivos ni espacios.

    Quita también lo que va entre paréntesis: ahí el prompt puede llevar una glossa de pronunciación
    («TRPV1 (te erre pe ve uno)», receta de REGLAS_PROMPT_OMNI.md) que no está en el guion y no debe saltar.
    """
    s = re.sub(r"\([^)]{0,80}\)", " ", str(s or ""))
    s = re.sub(r"\s+([,.;:!?])", r"\1", s)          # al quitar el paréntesis queda un espacio antes de la coma
    s = re.sub(r"\s+", " ", s).strip().lower()
    s = s.replace("...", "").replace("…", "")
    return re.sub(r"[áà]", "a", re.sub(r"[éè]", "e", re.sub(r"[íï]", "i", re.sub(r"[óò]", "o", re.sub(r"[úü]", "u", s))))).replace("ñ", "n")


def lineas_guion(corte):
    out = []
    for f in (mapa.get(corte) or {}).get("frases", []):
        for x in f.get("nuestro") or []:
            if x not in out:
                out.append(x)
    return out


sel = sorted(pathlib.Path("_mesa_local/items").glob("V_T*.json"))
if a.tomas:
    want = {t.upper() for t in a.tomas}
    sel = [p for p in sel if p.stem[2:].upper() in want]


def frases(texto):
    """Sentencias dentro de un texto citado (el prompt puede citar dos líneas del guion seguidas)."""
    return [norm(x) for x in re.split(r'(?<=[.!?])\s+', re.sub(r'[¿¡""“”]', "", str(texto or ""))) if norm(x)]


malas = 0
for p in sel:
    d = json.loads(p.read_text(encoding="utf-8"))
    t = d.get("titulo") or p.stem[2:]
    pr = norm(d.get(a.campo) or "")
    guion = lineas_guion(t.split("+")[0])
    gnorm = [norm(x) for x in guion]
    faltan = [x for x in guion if norm(x) not in pr]
    # lo que el prompt dice entre comillas y no está en el guion (sentencia a sentencia)
    cit = []
    for bloque in re.findall(r'"([^"]{8,})"', d.get(a.campo) or ""):
        for s in frases(bloque):
            if not any(s in g or g in s for g in gnorm):
                cit.append(s)
    if not faltan and not cit:
        print("%s: OK (%d líneas del guion, todas en el prompt)" % (t, len(guion)))
        continue
    malas += 1
    print("%s: REVISAR" % t)
    for x in faltan:
        print("   - falta del prompt: %s" % x)
    for c in cit:
        print("   - citado en el prompt y no está en el guion: %s" % c[:120])

print("\ntarjetas con diferencia:", malas, "de", len(sel), "| campo revisado:", a.campo)
if malas:
    print("Corregir en el spec (_mesa_local/seed_video/) y re-sembrar con --forzar, o editar el prompt en la mesa.")
