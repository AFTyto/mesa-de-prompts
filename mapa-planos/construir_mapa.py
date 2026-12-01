"""Construye el MAPA DE PLANOS de un clon IA Drama (lanzar desde la carpeta del proyecto: necesita REFERENCIA/fichas/FICHAS_*.json y REFERENCIA/frames/). Antes: V561. Construye desde las fichas: tomas, duracion, habla estimada, mirada, sustituciones, reparto y escenarios."""
import json, math, re, collections
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_comun"))
from pbb import PROY, salida, COMFY, tc, sec
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = str(PROY); REF = os.path.join(ROOT, "REFERENCIA")
import glob
_c = [g for g in glob.glob(os.path.join(REF, "fichas", "*.json")) if not re.search(r"fichas_[A-Za-z]\.json$", g, re.I)]
assert len(_c) == 1, f"se esperaba un unico FICHAS_*.json unido en REFERENCIA/fichas, hay: {_c}"
fichas = json.load(open(_c[0], encoding="utf-8"))
def sec(tc): h, m, s, f = map(int, tc.split(":")); return h * 3600 + m * 60 + s + f / 24
def tc(t): f = round(t * 24); return f"{f//86400:02d}:{f//1440%60:02d}:{f//24%60:02d}:{f%24:02d}"
# ---- escenarios canonicos
LOC = [("hospital", "HOSPITAL (oficina de enfermeria)"), ("estacionamiento exterior", "ESTACIONAMIENTO EXTERIOR"), ("coche", "INTERIOR DEL COCHE"),
       ("super", "SUPER (pasillo de frutas)"), ("jard", "JARDIN Y ENTRADA DE LA CASA (de dia)"), ("puerta de entrada", "JARDIN Y ENTRADA DE LA CASA (de dia)"), ("calle y entrada", "JARDIN Y ENTRADA DE LA CASA (de dia)"),
       ("salón", "SALON DE BAILE (reencuentro)"), ("salon", "SALON DE BAILE (reencuentro)"), ("escenario", "SALON DE BAILE (reencuentro)"), ("pista", "SALON DE BAILE (reencuentro)"),
       ("dormitorio", "RECAMARA DE MARI"), ("recámara", "RECAMARA DE MARI"), ("recamara", "RECAMARA DE MARI"),
       ("junto a la encimera", "COCINA DE DIA (escena 10: encimera y persianas)"), ("junto a la ventana", "COCINA DE DIA (escena 10: encimera y persianas)"), ("plano más abierto", "COCINA DE DIA (escena 10: encimera y persianas)"), ("encimera con taza", "COCINA DE DIA (escena 10: encimera y persianas)"),
       ("por la mañana", "COMEDOR / COCINA DE MARI POR LA MANANA"), ("comedor", "COMEDOR DE LA CASA (cena familiar)"), ("cocina", "COCINA DE MARI (de noche, mesa redonda)"), ("casa de mari", "COCINA DE MARI (de noche, mesa redonda)")]
def loc(s):
    t = s.lower()
    for k, v in LOC:
        if k in t: return v
    return "OTRO: " + s
def base_name(p): return re.split(r"\s*\(", p)[0].strip().upper().replace("MÓNICA", "MONICA")
# ---- habla estimada
def sil(txt): return len(re.findall(r"[aeiouáéíóúü]+", txt.lower()))
def habla_s(txt):
    p = len(re.findall(r"[,.;:?!¿¡]", txt)); return sil(txt) / 5.2 + 0.25 * p + 0.6
def limpia(lg):
    if not lg: return ""
    out = []
    for l in re.split(r"\s*/\s*(?=[A-ZÁÉÍÓÚ])|\n", lg):
        l = re.sub(r"\(primera parte de:.*", "", l); l = re.sub(r"\(continuaci[oó]n\)", "", l)
        l = re.sub(r"^[A-ZÁÉÍÓÚÑ ]+(\([^)]*\))?\s*:\s*", "", l.strip()); out.append(l.strip())
    return " ".join(out)
groups = collections.defaultdict(list)
for i, f in enumerate(fichas):
    if f["linea_guion"]: groups[f["linea_guion"].strip()].append(i)
gruporepe = {}
for lg, idxs in groups.items():
    if len(idxs) > 1 and all(idxs[k + 1] == idxs[k] + 1 for k in range(len(idxs) - 1)):
        for i in idxs: gruporepe[i] = (lg, idxs)
mapa = []
for i, f in enumerate(fichas):
    n = str(f["n"]); d = round(sec(f["fin"]) - sec(f["inicio"]), 2)
    txt = limpia(f["linea_guion"]); h = round(habla_s(txt), 2) if txt else 0
    nota_d = ""
    if i in gruporepe:
        lg, idxs = gruporepe[i]; htot = habla_s(limpia(lg)); dtot = sum(sec(fichas[k]["fin"]) - sec(fichas[k]["inicio"]) for k in idxs)
        h = round(htot * (sec(f["fin"]) - sec(f["inicio"])) / dtot, 2) if dtot else h
        nota_d = f"linea compartida con clips {fichas[idxs[0]]['n']}-{fichas[idxs[-1]]['n']}: habla total ~{htot:.1f}s en {dtot:.1f}s de plano" + (" (NO CABE: acortar la frase o alargar)" if htot > dtot else "")
    vo = "voz en off" in (f["quien_habla"] or "").lower() or "(voz en off)" in (f["linea_guion"] or "").lower()
    h_vo = h if vo else 0
    if vo: h = 0; nota_d = ""
    objetivo = max(d, h)
    take = min(15, max(3, math.ceil(objetivo)))
    aviso = []
    if h > d + 0.3 and i not in gruporepe: aviso.append(f"el habla estimada ({h:.1f}s) pasa del plano ({d:.1f}s): alargar el tramo a {take}s (decision de Lino 7 nov) o acortar la frase")
    if d < 3: aviso.append(f"plano de {d:.1f}s: Omni minimo 3s, se genera de 3s y se recorta a {d:.1f}s")
    if nota_d and "NO CABE" in nota_d: aviso.append(nota_d)
    if vo: aviso.append(f"voz en off (~{h_vo:.1f}s de narracion sobre este plano): la VO se graba aparte y no alarga la toma")
    pers = [base_name(p) for p in f["personajes"]]; pers = list(dict.fromkeys(pers))
    md = f.get("mirada_decision")
    if f.get("a_camara_final") or f.get("etiqueta_a_camara"): mir = "A CAMARA (mira al lente)"; z = None
    elif md and md.startswith("NO"):
        mir = "NO mira a camara: " + md; txtm = json.dumps(f["mirada"], ensure_ascii=False).lower()
        izq, der = "izquierda" in txtm, "derecha" in txtm; z = (-0.07 if izq and not der else (0.07 if der and not izq else None))
    else: mir = "como el original: " + json.dumps(f["mirada"], ensure_ascii=False); z = None
    cast = [p for p in pers if p not in ("FIGURANTE",)]
    prompt = (f"Using image 1 (reference frame of clip {n}) as the exact base, keep composition, camera, pose, hands/objects, wardrobe, light and background; change ONLY the identity of "
              f"{', '.join(cast) if cast else 'the people'} to the approved Mexican characters of the cast sheets (ignore the gaze, pose and background of the cast sheets). "
              f"Gaze: {mir}. " + (f"Replace: {'; '.join(f['sustituir'])}. " if f["sustituir"] else "") + "Same format as the reference (3:4), then extend to 9:16 without zooming out.")
    mapa.append(dict(n=f["n"], clip_premiere=(int(re.match(r"\d+", n).group()) if n else None), inicio=f["inicio"], fin=f["fin"], dur_plano_s=d, escena=f["escena"],
        escenario_original=f["escenario"], escenario=loc(f["escenario"]), personajes=pers, camara=f["camara"], accion=f["accion"], quien_habla=f["quien_habla"],
        linea_guion=f["linea_guion"], habla_estimada_s=h, habla_vo_estimada_s=h_vo, es_voz_en_off=vo, toma_omni_s=take, mirada=mir, correccion_mirada_z_image_dx=z, sustituir=f["sustituir"],
        fotograma_referencia=f"REFERENCIA/frames/clip{n.zfill(4) if n.isdigit() else n}.png", prompt_imagen_borrador=prompt, avisos=aviso, notas_ficha=f.get("notas")))
json.dump(mapa, open(os.path.join(ROOT, "MAPA_PLANOS.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
# ---- resumen
tot = sum(m["toma_omni_s"] for m in mapa); print(len(mapa), "planos/tomas;", tot, "s de Omni;", round(tot * 0.07, 1), "USD a 720p (una pasada);", round(tot * 0.023, 1), "USD a 360p")
print("escenarios:"); [print(" ", c, k) for k, c in collections.Counter(m["escenario"] for m in mapa).most_common()]
print("reparto (planos donde sale):"); [print(" ", c, k) for k, c in collections.Counter(p for m in mapa for p in m["personajes"]).most_common()]
print("avisos:", sum(1 for m in mapa if m["avisos"]), "planos con aviso;", "mirada a camara:", sum(1 for m in mapa if m["mirada"].startswith("A CAMARA")), "| correccion z-image:", sum(1 for m in mapa if m["correccion_mirada_z_image_dx"]))
