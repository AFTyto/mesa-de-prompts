r"""Mesa de prompts - LECCIONES DE PROMPT: la memoria de los errores que el director ya corrigio, para no repetirlos.

Que hace:
  1. BALANCE: lee las notas del director (pedidos de cambio, notas de resultados rechazados, correcciones) de TODOS los proyectos con mesa (trabajo/videos/*/_mesa_local, sin los _SIM*),
     las clasifica en familias de error (lista cerrada, por palabras clave) y cuenta notas, tomas distintas y proyectos por familia, y cuantas siguen apareciendo DESPUES de que existiera su leccion.
  2. LECCIONES: formulas/lecciones.json guarda una regla de prompt por familia (la que Claude debe aplicar al escribir). `--para T##` imprime solo las que tocan a esa toma (pocas lineas).
  3. CIERRE DEL CIRCUITO: cambios_mesa.py etiqueta cada nota nueva del director con su familia y dice si ya habia leccion (entonces no se aplico: reescribirla mas fuerte) o no (proponer una).

Uso (desde trabajo/videos/<Vxx>/ salvo --balance, que mira todos los proyectos):
    python <repo>\herramientas\artefactos\mesa_de_prompts\lecciones.py --balance [--proyectos V565,V569] [--guardar]   # tabla de familias (--guardar escribe veces/ultima_vez en lecciones.json)
    python ...\lecciones.py --para T05                         # lecciones que tocan a esa toma (segun su tarjeta)
    python ...\lecciones.py --listar                           # todas las lecciones, una linea cada una
    python ...\lecciones.py --anadir FAMILIA --regla "..." [--aplica dialogo,paquete] [--titulo "..."]   # crea o reemplaza la leccion de esa familia (queda 'por_validar' hasta que Anton la confirme)
    python ...\lecciones.py --validar FAMILIA                  # pasa la leccion a 'activa' (Anton la confirmo con un clip aprobado)
    python ...\lecciones.py --clasificar "texto de una nota"   # dice a que familias pertenece
No genera nada ni gasta. Es una ayuda para escribir mejores prompts; la decision visual sigue siendo del director."""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import datetime
import json
import pathlib
import re
import sys

AQUI = pathlib.Path(__file__).resolve().parent
LECC = AQUI / "formulas" / "lecciones.json"
VIDEOS = AQUI.parents[2] / "trabajo" / "videos"

# familia -> (titulo, regex sobre la nota en minusculas). Una nota puede caer en varias.
FAMILIAS = {
    "fondo": ("Fondo, escenario o iluminacion distintos del plano", r"fondo|escenario|ilumina|saturad|plano (m[aá]s )?cerrad|muy abierto|contraplano|misma luz|la luz"),
    "atrezzo": ("Objeto de mas, de menos o equivocado", r"taza|vaso|ramo|\bmesa\b|vela|mesero|mecero|paquetes? desaparec|pastillas|picaporte|cartel|herbie|sobra|elimin|desaparec"),
    "paquete": ("Paquete mal integrado, grande, cortado o con texto mal", r"paquete|bolsa|18 en 1|integra|est[aá]ndar de oro|desenfoque|mal escrito"),
    "emocion": ("Emocion o intensidad no constante (escala, tibia o fingida)", r"enojad|furi|grit|desesper|rasposa|emoci|arrepent|suplic|fingido|siempre rojo|no se va poniendo|escala|falta .*acting"),
    "accion_dialogo": ("Accion y dialogo por separado, o ritmo lento/rapido", r"mientras|r[aá]pid|lent[oa]|pausa|clip (est[aá] )?larg|demasiado larga|ritmo|violent|alargar"),
    "pose_inicial": ("Estado o pose del segundo 0 equivocado", r"comienza|desde el inicio|de repente|derrepente|de la nada|erguid|inclinad|se para|al frente|ya deja|a la mitad de la accion"),
    "audio": ("Audio: sobrante, frases que faltan, voz que cambia, frase de otro hablante", r"alucin|sobrante|falta(n)? (mucho )?(de )?(las )?frases|falta mucho texto|\bvoz\b|audio|dialogo (est[aá] )?mal|la est[aá] diciendo|subtitulo|falla al final|dice la"),
    "mirada": ("Mirada o lado izquierda/derecha del plano", r"mir(a|ando|ar)\b|izquierda|derecha|a c[aá]mara|ver(la)? a c[aá]mara"),
    "camara": ("Camara: zoom, corte, plano secuencia", r"zoom|plano secuencia|hay un corte|toma continua|encuadre|c[aá]mara en mano|plano continuo"),
    "interaccion_objeto": ("Interaccion fisica con un objeto (soltar, agarrar, colocar)", r"pesa|agarr|tira|soltar|apoya|deja el|dejar|bajarse|pants|sacudir|lo tira|a la boca"),
    "identidad": ("Identidad, cuerpo o aspecto del personaje", r"se parece|igual al|panza|embarazad|esbelt|pechos|piel|buzo|pelo|retrato|rollos|pies|ojeras|m[aá]s joven|inflamad|hinchaz|acostada"),
    "swap": ("Swap o retoque que no copia la referencia aprobada", r"swap|frame de referencia|cara roja|enfocad|n[ií]tid|referencia aprobada|nuestro paquete"),
    "continuidad": ("Toma que depende de otra y no copia su orden, fondo o estado", r"depende de la otra|orden del|diferente a las otras|misma escena|mismo (fondo|que t)|que t\d+|como (en )?t\d+|el t\d+ (original|aprobad)"),
    "repetir_aprobado": ("Variante que reinventa en vez de repetir lo que ya salio perfecto", r"repetir (eso|lo)|sali[oó] perfecto|nada m[aá]s|mismo que el hook|lo mismo que"),
    "error_original": ("Error heredado del original (no es fallo nuestro: decidir corregir o ignorar)", r"desde el original|el original (tampoco|tiene|hay)|error de generaci|problema est[aá] en el original|mal desde el original|ese tampoco"),
    "moderacion": ("Bloqueo de moderacion", r"moderaci|bloqueo"),
    "interpretacion": ("Intencion de la escena mal leida", r"no hay enojo|interpretaci|es un esposo|se siente|intenci|es culpabilidad|lo que cura"),
    "frame_base": ("El fallo viene del frame/imagen base, no del prompt", r"im[aá]?gen base|iamgen base|frame base|frame inicial|problema es la i|fall[oó] el frame"),
}
IGNORAR = re.compile(r"^(QC autom|Generada por|Hecha por Anton en Flow|Gu[ií]a de Anton|Retoque de v|Pas[oó] la moderaci|Swap solo de|Variante (delgada|gorda)|La interpretacion y conclusiones)", re.I)


def clasificar(texto):
    t = " ".join(str(texto or "").lower().split())
    return [f for f, (_, rx) in FAMILIAS.items() if re.search(rx, t)]


def base_toma(titulo):
    m = re.match(r"([TP]\d+(?:\s*\+\s*[TP]\d+)?)", str(titulo or ""))
    return m.group(1).replace(" ", "") if m else str(titulo or "")


def proyectos(sel=None):
    out = []
    for d in sorted(VIDEOS.glob("*")):
        if d.name.startswith("_SIM") or not (d / "_mesa_local" / "items").exists():
            continue
        if sel and d.name not in sel:
            continue
        out.append(d)
    return out


def notas(proy):
    """Notas del director de un proyecto: [{proy, toma, fase, tipo, fecha, nota}] sin duplicados."""
    vistos, res = set(), []
    for f in sorted((proy / "_mesa_local" / "items").glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        d = d.get("data", d)
        titulo, fase = d.get("titulo", f.stem), d.get("fase", "")
        cand = []
        for r in d.get("resultados") or []:
            if r.get("estado") == "corregir" and r.get("nota"):
                cand.append(("resultado", r["nota"], r.get("fecha")))
        if d.get("estado") == "corregir" and d.get("nota_estado"):
            cand.append(("prompt", d["nota_estado"], None))
        for h in d.get("historial") or []:
            if h.get("nota"):
                cand.append(("pedido", h["nota"], h.get("fecha")))
        if isinstance(d.get("correcciones"), str) and d["correcciones"].strip():
            cand.append(("correccion", d["correcciones"], None))
        for tipo, n, fecha in cand:
            n = " ".join(str(n).split())
            if IGNORAR.match(n):
                continue
            k = (n[:80].lower(),)
            if k in vistos:
                continue
            vistos.add(k)
            res.append({"proy": proy.name, "toma": base_toma(titulo), "fase": fase, "tipo": tipo, "fecha": fecha, "nota": n})
    return res


def cargar():
    if LECC.exists():
        return json.loads(LECC.read_text(encoding="utf-8"))
    return {"lecciones": []}


def guardar(db):
    LECC.parent.mkdir(exist_ok=True)
    LECC.write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding="utf-8")


def leccion_de(db, fam):
    return next((l for l in db["lecciones"] if l["familia"] == fam), None)


def balance(sel, guardar_=False):
    db = cargar()
    todas = []
    for p in proyectos(sel):
        todas += notas(p)
    if not todas:
        print("No hay notas del director en los proyectos con mesa.")
        return
    cuenta = {f: {"n": 0, "tomas": set(), "proys": set(), "despues": 0, "ult": ""} for f in FAMILIAS}
    sin_fam = 0
    for x in todas:
        fams = clasificar(x["nota"])
        if "error_original" in fams:
            fams = ["error_original"]
        if not fams:
            sin_fam += 1
        for f in fams:
            c = cuenta[f]
            c["n"] += 1
            c["tomas"].add((x["proy"], x["toma"]))
            c["proys"].add(x["proy"])
            lec = leccion_de(db, f)
            if x["fecha"]:
                c["ult"] = max(c["ult"], x["fecha"])
                if lec and lec.get("desde") and x["fecha"] > lec["desde"]:
                    c["despues"] += 1
    print(f"BALANCE DE ERRORES (notas del director: {len(todas)} en {len({x['proy'] for x in todas})} proyectos; {sin_fam} sin familia)\n")
    print("familia | notas | tomas | proyectos | leccion | tras la leccion")
    for f, c in sorted(cuenta.items(), key=lambda kv: (-len(kv[1]["tomas"]), -kv[1]["n"])):
        if not c["n"]:
            continue
        lec = leccion_de(db, f)
        est = (lec["id"] + " " + lec.get("estado", "")) if lec else "SIN LECCION"
        print(f"{f} | {c['n']} | {len(c['tomas'])} | {','.join(sorted(c['proys']))} | {est} | {c['despues'] if lec and lec.get('desde') else '-'}")
        if guardar_ and lec:
            lec["veces"] = len(c["tomas"])
            lec["ultima_vez"] = c["ult"] or lec.get("ultima_vez", "")
    if guardar_:
        guardar(db)
        print("\n(veces y ultima_vez guardadas en lecciones.json)")


FASE_TAG = {"swapA": "swap", "limpios": "limpios", "paqplanos": "paquete", "producto": "paquete", "hojas": "hojas", "retratos": "retratos", "escenarios": "escenarios", "frames_finales": "swap", "broll": "broll"}


def etiquetas_toma(it):
    if it.get("fase") in FASE_TAG:   # piezas de imagen: solo lecciones de su fase (las de dialogo/emocion/etc. son de video)
        return {"imagen", FASE_TAG[it["fase"]]}
    t = {"general"}
    if it.get("dialogo") or it.get("original_texto"):
        t.add("dialogo")
    if any(re.search(r"paquete|empaque|packshot", r.get("path", ""), re.I) for r in it.get("refs") or []):
        t.add("paquete")
    txt = " ".join(str(it.get(k) or "") for k in ("subtitulo", "ficha_ia", "prompt_final", "prompt_es")).lower()
    if re.search(r"zoom|travelling|plano secuencia|c[aá]mara", txt):
        t.add("camara")
    if re.search(r"agarra|suelta|deja |coloca|toma el|sostiene|bolso|vaso|pesa|celular|llaves", txt):
        t.add("objeto")
    if it.get("motor_manual") or it.get("ruta") == "seedance":
        t.add("seedance")
    if re.search(r"swap|retoque|frame", str(it.get("fase") or "") + txt):
        t.add("swap")
    return t


def vigente(l, proy):
    """Una leccion con ambito 'proyecto' solo vale en el proyecto donde se escribio (una indicacion puntual no se aplica a otro video). Sin ambito = regla general."""
    if l.get("ambito") == "proyecto":
        return l.get("proyecto") == pathlib.Path(proy).resolve().name
    return True


def para(proy, tomas):
    db = cargar()
    for t in tomas:
        p = proy / "_mesa_local" / "items" / f"V_{t}.json"
        if not p.exists():
            print(f"{t}: no existe la tarjeta")
            continue
        it = json.loads(p.read_text(encoding="utf-8"))
        it = it.get("data", it)
        tags = etiquetas_toma(it)
        sel = [l for l in db["lecciones"] if l.get("estado") != "resuelta" and vigente(l, proy) and (set(l.get("aplica") or ["general"]) & tags)]
        sel.sort(key=lambda l: -int(l.get("veces") or 0))
        print(f"LECCIONES para {t} (tipo: {', '.join(sorted(tags))}):")
        for l in sel[:8]:
            print(f"  [{l['id']}{'' if l.get('estado') == 'activa' else ' por validar'}] {l['titulo']}: {l['regla']}")
        if not sel:
            print("  (ninguna aplicable)")


def anadir(fam, regla, aplica, titulo, ambito="proyecto"):
    if fam not in FAMILIAS:
        raise SystemExit(f"Familia desconocida: {fam}. Opciones: {', '.join(FAMILIAS)}")
    db = cargar()
    lec = leccion_de(db, fam)
    hoy = datetime.date.today().isoformat()
    if lec:
        lec.update({"regla": regla, "estado": "por_validar", "desde": hoy, "ambito": ambito, "proyecto": pathlib.Path(".").resolve().name})
        if aplica:
            lec["aplica"] = aplica
        if titulo:
            lec["titulo"] = titulo
    else:
        n = len(db["lecciones"]) + 1
        db["lecciones"].append({"id": f"L{n:02d}", "familia": fam, "titulo": titulo or FAMILIAS[fam][0], "regla": regla, "aplica": aplica or ["general"], "estado": "por_validar", "desde": hoy, "veces": 0, "ambito": ambito, "proyecto": pathlib.Path(".").resolve().name})
    guardar(db)
    print(f"Leccion de '{fam}' guardada (por validar hasta que Anton la confirme).")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tomas", nargs="*")
    ap.add_argument("--proyecto", default=".")
    ap.add_argument("--proyectos")
    ap.add_argument("--balance", action="store_true")
    ap.add_argument("--guardar", action="store_true")
    ap.add_argument("--para", action="store_true")
    ap.add_argument("--listar", action="store_true")
    ap.add_argument("--anadir")
    ap.add_argument("--regla")
    ap.add_argument("--aplica")
    ap.add_argument("--titulo")
    ap.add_argument("--ambito", choices=["proyecto", "regla"], default="proyecto", help="proyecto (por defecto): solo vale en este video; regla: vale en todos (solo si Anton dijo es regla)")
    ap.add_argument("--validar")
    ap.add_argument("--clasificar")
    a = ap.parse_args()
    sel = set(a.proyectos.split(",")) if a.proyectos else None
    if a.balance:
        balance(sel, a.guardar)
    elif a.listar:
        for l in cargar()["lecciones"]:
            print(f"{l['id']} [{l.get('estado')}] {l['familia']} · veces {l.get('veces', 0)} · {l['titulo']}: {l['regla'][:140]}")
    elif a.anadir:
        if not a.regla:
            raise SystemExit("Falta --regla")
        anadir(a.anadir, a.regla, a.aplica.split(",") if a.aplica else None, a.titulo, a.ambito)
    elif a.validar:
        db = cargar()
        lec = leccion_de(db, a.validar)
        if not lec:
            raise SystemExit("No hay leccion de esa familia")
        lec["estado"] = "activa"
        if lec.get("ambito") == "proyecto" and a.ambito == "regla":
            lec["ambito"] = "regla"
        guardar(db)
        print("Leccion activa.")
    elif a.clasificar:
        print(", ".join(clasificar(a.clasificar)) or "(sin familia)")
    elif a.para:
        para(pathlib.Path(a.proyecto).resolve(), a.tomas)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
