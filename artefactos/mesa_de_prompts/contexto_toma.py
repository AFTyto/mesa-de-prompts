r"""Mesa de prompts - CONTEXTO PARA ESCRIBIR EL PROMPT DE UNA TOMA (~400-700 tokens), todo en un bloque, sin abrir la tarjeta entera.

Junta lo que Claude necesita ademas de entender el clip: (1) la intencion de la escena y de cada actor ya aprobada, (2) donde encaja la toma en el arco de la historia,
(3) como entra y como sale la toma por sus vecinas (emocion, ultima/primera frase, para frases compartidas y emocion constante; NO ropa ni raccord de imagen: eso lo deciden las imagenes),
(4) las lecciones de prompt que tocan a esta toma (formulas/lecciones.json), (5) lo que ya fallo en esta toma (notas del director de intentos anteriores).
El arco se lee de _mesa_local/criterio_proyecto.md, seccion «Arco», con lineas tipo `T05-T08: aqui el marido se rompe por primera vez`.
Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\contexto_toma.py T05 [T06 ...]
No genera nada ni gasta. No sustituye a mapa_acciones.py ni al visor de Gemini: es lo que rodea a la toma."""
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

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import lecciones as L  # noqa: E402
import escenas as ESC  # noqa: E402


def corto(t, n):
    t = " ".join(str(t or "").split())
    return t if len(t) <= n else t[: n - 1] + "…"


def tarjeta(proy, t):
    """Una toma de video por su codigo (T05, P015) o cualquier tarjeta por su id (A_P009, P_P017, esc_E01, hoja_roxana...)."""
    p = proy / "_mesa_local" / "items" / f"V_{t}.json"
    if not p.exists():
        p = proy / "_mesa_local" / "items" / f"{t}.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text(encoding="utf-8"))
    return d.get("data", d)


def num(t):
    m = re.match(r"[TP](\d+)", t)
    return int(m.group(1)) if m else None


def arco(proy, t):
    p = proy / "_mesa_local" / "criterio_proyecto.md"
    n = num(t)
    if not p.exists() or n is None:
        return None
    dentro = False
    for ln in p.read_text(encoding="utf-8").splitlines():
        if ln.startswith("#"):
            dentro = "arco" in ln.lower()
            continue
        if not dentro:
            continue
        m = re.match(r"^\W*[TP](\d+)(?:\s*(?:-|–|a)\s*[TP]?(\d+))?\s*[:.]\s*(.+)", ln.strip())
        if m and int(m.group(1)) <= n <= int(m.group(2) or m.group(1)):
            return m.group(3).strip()
    return None


def actores(it):
    return "; ".join(f"{a.get('actor')}: {corto(a.get('siente'), 50)} / {corto(a.get('cambia'), 50)}" for a in (it.get("intenciones") or []))


def vecina(proy, t, delta):
    n = num(t)
    if n is None:
        return None
    pre, ancho = t[0], len(re.match(r"[TP](\d+)", t).group(1))
    for suf in ("", " b", " c", "B"):
        d = tarjeta(proy, f"{pre}{n + delta:0{ancho}d}{suf}")
        if d:
            return d
    return None


def ver(proy, t):
    it = tarjeta(proy, t)
    if not it:
        print(f"{t}: no existe la tarjeta")
        return
    print(f"CONTEXTO de {t}" + (f" [{it.get('fase')}]" if it.get("fase") not in (None, "video") else ""))
    if it.get("depende"):
        dep = tarjeta(proy, it["depende"])
        if dep:
            ok = any(r.get("estado") == "aprobado" for r in dep.get("resultados") or []) and dep.get("estado") == "aprobado"
            print(f"  DEPENDE DE {dep.get('titulo')} [{dep.get('fase')}]: {'aprobado' if ok else 'NO APROBADO AUN (' + str(dep.get('estado')) + '): apruébalo antes de generar esto'}")
    e = it.get("intencion_escena") or {}
    if e:
        print(f"  ESCENA: pasa {corto(e.get('que_pasa'), 140)} | sirve {corto(e.get('para_que'), 100)} | tono {corto(e.get('tono'), 80)} [{it.get('intencion_estado') or 'pendiente'}]")
    if it.get("intenciones"):
        print(f"  ACTORES: {actores(it)}")
    edb = ESC.cargar(proy)
    cod = it.get("titulo") or t
    esc = ESC.escena_de(edb, cod) or next((e for e in (edb or {}).get("escenas", []) if e.get("id") == it.get("escena_id")), None)
    if esc:
        lado = ESC.lado_de(esc, cod)
        print(f"  ESCENA {esc.get('id')} ({esc.get('desde')}-{esc.get('hasta')}) {esc.get('nombre')}: espacio {corto(esc.get('espacio'), 110)} | luz {corto(esc.get('luz'), 50)} | fijos: {corto(', '.join(esc.get('objetos_fijos') or []), 110)}")
        anc = ESC.ancla_de(proy, esc, lado)
        sin_lado = bool(lado and lado.get('nombre') != 'principal' and not lado.get('ancla'))
        print(f"    ESCENARIO: {'ANCLA aprobada ' + anc if anc else 'sin ancla aprobada: aprueba antes el escenario de esta escena (fase Escenarios)'}"
              + (f" · lado «{lado.get('nombre')}»: {corto(lado.get('descripcion'), 80)}" + (" (este lado aún no tiene ancla propia: apruébalo una vez y reutilízalo)" if sin_lado else "") if lado else "") + ". El encuadre de esta toma lo manda el original; el escenario, el ancla.")
    eo = it.get("error_original")
    if eo:
        dec = eo.get("decision") or "POR DECIDIR (recomendada: %s)" % eo.get("recomendada")
        guia = {"corregir": "escribe el prompt como la escena, NO como el original", "ignorar": "clona el original tal cual, no lo corrijas", "preguntar": "pregunta al director antes de escribir"}.get(eo.get("decision"), "no escribas aun: el director debe decidir")
        print(f"  ERROR DEL ORIGINAL [{dec}]: {corto(eo.get('descripcion'), 140)} -> {guia}")
    a = arco(proy, cod)
    print(f"  ARCO: {a}" if a else "  ARCO: (sin linea en criterio_proyecto.md; la pasada completa de Gemini lo escribe)")
    for nombre, delta in (("ANTES", -1), ("DESPUES", 1)):
        v = vecina(proy, t, delta)
        if not v:
            continue
        dlg = v.get("dialogo") or []
        frase = (dlg[-1] if delta < 0 else dlg[0]) if dlg else ""
        print(f"  {nombre} ({v.get('titulo')}): {actores(v) or 'sin intencion'}" + (f" | {'ultima' if delta < 0 else 'primera'} frase: {corto(frase, 90)}" if frase else ""))
    tags = L.etiquetas_toma(it)
    db = L.cargar()
    sel = [x for x in db["lecciones"] if x.get("estado") != "resuelta" and L.vigente(x, pathlib.Path(".")) and (set(x.get("aplica") or ["general"]) & tags)]
    sel.sort(key=lambda x: -int(x.get("veces") or 0))
    print(f"  LECCIONES (tipo: {', '.join(sorted(tags))}):")
    for x in sel[:6]:
        print(f"    [{x['id']}] {x['titulo']}: {corto(x['regla'], 230)}")
    fallos = [r for r in (it.get("resultados") or []) if r.get("estado") == "corregir" and r.get("nota") and not L.IGNORAR.match(r["nota"])]
    for r in fallos[-3:]:
        print(f"  YA FALLO v{r.get('v')}: {corto(r['nota'], 200)}  [{', '.join(L.clasificar(r['nota'])) or '-'}]")
    for x in (it.get("historial") or [])[-3:]:
        if x.get("nota"):
            print(f"  PEDIDO ({', '.join(x.get('etq') or []) or 'sin etiqueta'}): {corto(x['nota'], 200)}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    proy = pathlib.Path(".").resolve()
    for t in args:
        ver(proy, t)
