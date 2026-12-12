r"""Mesa de prompts - valida los specs de tomas de video (_mesa_local/seed_video/T*.json) ANTES de sembrarlos.
Comprueba: JSON valido, campos obligatorios, duracion entera 3-15, ruta, <= 6 refs y que existan, frame inicial primero, claves de interpretacion,
prompt sin etiquetas @ImageN / <FIRST_FRAME>, palabras que rebajan la emocion, y que cada frase de dialogo del corte aparezca en el prompt.
Uso (desde trabajo/videos/<Vxx>/):  python <repo>\herramientas\artefactos\mesa_de_prompts\validar_specs.py
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import json
import pathlib
import re
import sys

raiz = pathlib.Path(".")
mapa = {c["corte"]: c for c in json.load(open("mapa_guion_cortes.json", encoding="utf-8"))}
CLAVES = ["quien", "emocion", "miradas", "manos", "camara", "inicio", "fin"]
OBL = ["escena", "quienes", "complejidad", "duracion", "ruta", "refs", "interpretacion", "riesgos", "prompt_es"]
RARAS = ["calculado", "sin llorar", "contenido", "@Image", "<FIRST_FRAME>", "<IMAGE_REF"]
TRANSICIONES = ["fundido", "fade", "transicion", "transición", "disuelve", "disolvencia", "cross dissolve", "crossfade"]  # regla V611: sin fades ni transiciones en prompts, eso se hace en postpro
malos, ok = 0, 0
for p in sorted((raiz / "_mesa_local" / "seed_video").glob("T*.json")):
    m = re.fullmatch(r"T(\d+)\.json", p.name)
    if not m:
        continue
    n = int(m.group(1))
    prob = []
    try:
        s = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"{p.name}: JSON NO VALIDO: {e}")
        malos += 1
        continue
    for k in OBL:
        if k not in s or s[k] in ("", None, []):
            prob.append(f"falta {k}")
    d = s.get("duracion")
    if not isinstance(d, int) or not 3 <= d <= 15:
        prob.append(f"duracion {d!r} (debe ser entera 3-15)")
    if s.get("complejidad") not in ("simple", "media", "alta"):
        prob.append(f"complejidad {s.get('complejidad')!r}")
    refs = s.get("refs", [])
    if len(refs) > 6:
        prob.append(f"{len(refs)} refs (max 6)")
    for r in refs:
        if not (raiz / r[0]).exists():
            prob.append(f"no existe la ref {r[0]}")
    fi = s.get("frame_inicial", f"TOMAS/APROBADAS/T{n:02d}.png")
    if refs and refs[0][0] != fi:
        prob.append(f"la primera ref ({refs[0][0]}) no es el frame inicial ({fi})")
    if not (raiz / fi).exists():
        prob.append(f"no existe el frame inicial {fi}")
    for k in CLAVES:
        if k not in s.get("interpretacion", {}):
            prob.append(f"interpretacion sin {k}")
    pr = s.get("prompt_es", "")
    avisos = []
    for r in RARAS:
        if r.lower() in pr.lower():
            (prob if r.startswith(("@", "<")) else avisos).append(f"el prompt contiene «{r}»" if r.startswith(("@", "<")) else f"revisar que «{r}» no rebaje la emocion")
    for t_ in TRANSICIONES:
        if t_ in pr.lower():
            prob.append(f"el prompt pide «{t_}»: sin fades ni transiciones en el prompt (se hace en postpro)")
    for w_ in s.get("palabras_que_no_se_oyen", []):
        if w_.lower() in pr.lower():
            prob.append(f"el prompt contiene «{w_}», que el personaje no debe decir: describe el gesto, no la palabra")
    union = s.get("union") or [n]
    frases = []
    for c in union:
        for f in mapa.get(f"T{c:02d}", {}).get("frases", []):
            for x in f["nuestro"]:
                if "(voz en off)" not in x and x not in frases:
                    frases.append(x.split(": ", 1)[1])
    # las frases que Claude puso en el prompt deben ser textuales (sin rellenos): se avisa de las que no aparecen (pueden ir en otro corte por la regla de reparto)
    faltan = [f for f in frases if f.rstrip(".?!¿¡ ").lower()[:25] not in pr.lower()]
    if faltan and "dialogo" in str(s.get("extra", "")) is False:
        pass
    print(f"{p.name}: " + ("OK" if not prob else "PROBLEMAS: " + "; ".join(prob)) + (f"  [AVISO: {'; '.join(avisos)}]" if avisos else "")
          + (f"  [frases del corte no citadas en el prompt: {len(faltan)}]" if faltan else ""))
    malos += bool(prob)
    ok += not prob
print(f"\n{ok} specs correctos, {malos} con problemas")
sys.exit(1 if malos else 0)
