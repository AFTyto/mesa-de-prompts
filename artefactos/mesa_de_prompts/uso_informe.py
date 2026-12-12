r"""Mesa de prompts - INFORME DE USO: que sobra y que falta, a partir de _mesa_local/uso/uso.jsonl (+ tiempos.json y, si se pide, el chat de Claude).

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\uso_informe.py                 # escribe _mesa_local/uso/INFORME_USO.md y muestra el resumen
    python ...\uso_informe.py --chat auto                                                 # suma tambien el chat de Claude (herramientas llamadas y tokens) del proyecto
    python ...\uso_informe.py --chat C:\ruta\sesion.jsonl                                 # un chat concreto
Secciones: resumen, tiempo por fase, orden real de las fases, acciones mas usadas, controles ofrecidos que NO se usaron (candidatos a sobrar), ciclos de correccion por toma,
compuertas saltadas, errores, notas de uso (falta / sobra / bug / idea), scripts que ha usado Claude y (con --chat) coste del chat por herramienta.
Solo lee; no genera nada ni gasta."""
import argparse
import collections
import datetime
import json
import pathlib
import re
import sys


def cargar(proy):
    f = pathlib.Path(proy) / "_mesa_local" / "uso" / "uso.jsonl"
    out = []
    if f.is_file():
        for l in f.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(l))
            except Exception:
                pass
    return out


def hms(s):
    s = int(s or 0)
    return f"{s // 3600} h {s % 3600 // 60:02d} min" if s >= 3600 else f"{s // 60} min"


def top(c, n=20):
    return [f"- {k}: {v}" for k, v in c.most_common(n)]


def chat_stats(ruta):
    """Herramientas llamadas, scripts de la mesa lanzados por Bash y tokens (por peticion unica) de un chat de Claude Code."""
    tools = collections.Counter()
    scripts = collections.Counter()
    tok = collections.Counter()
    vistos = set()
    n_asist = 0
    for l in pathlib.Path(ruta).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            d = json.loads(l)
        except Exception:
            continue
        if d.get("type") != "assistant":
            continue
        m = d.get("message") or {}
        for c in m.get("content") or []:
            if c.get("type") == "tool_use":
                tools[c.get("name", "?")] += 1
                cmd = (c.get("input") or {}).get("command", "") if isinstance(c.get("input"), dict) else ""
                for s in re.findall(r"mesa_de_prompts[\\/]+([a-z_0-9]+)\.py", cmd or ""):
                    scripts[s] += 1
        rid = d.get("requestId") or d.get("uuid")
        u = m.get("usage") or {}
        if rid in vistos or not u:
            continue
        vistos.add(rid)
        n_asist += 1
        it = (u.get("iterations") or [u])[-1]
        tok["entrada"] += (it.get("input_tokens") or 0)
        tok["cache_lectura"] += (it.get("cache_read_input_tokens") or 0)
        tok["cache_escritura"] += (it.get("cache_creation_input_tokens") or 0)
        tok["salida"] += (it.get("output_tokens") or 0)
    return tools, scripts, tok, n_asist


def chat_auto(proy):
    base = pathlib.Path.home() / ".claude" / "projects"
    cand = []
    nombre = pathlib.Path(proy).resolve().name
    for f in base.glob("*/*.jsonl"):
        try:
            if nombre.encode() in f.read_bytes()[:400000]:
                cand.append(f)
        except Exception:
            pass
    return sorted(cand, key=lambda f: f.stat().st_mtime)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proyecto", default=".")
    ap.add_argument("--chat", default=None)
    a = ap.parse_args()
    proy = pathlib.Path(a.proyecto).resolve()
    ev = cargar(proy)
    if not ev:
        raise SystemExit("Aun no hay registro de uso en este proyecto (_mesa_local/uso/uso.jsonl). Abre la mesa y trabaja un rato.")
    L = []
    P = L.append
    t0, t1 = min(e["ts"] for e in ev), max(e["ts"] for e in ev)
    f = lambda ts: datetime.datetime.fromtimestamp(ts / 1000).strftime("%d %b %H:%M")
    ses = {e.get("ses") for e in ev if e.get("ses")}
    P(f"# Informe de uso de la mesa · {proy.name}\n")
    P(f"- Periodo: {f(t0)} -> {f(t1)} · {len(ev)} eventos · {len(ses)} sesiones de la pagina")
    por = collections.Counter(e["e"] for e in ev)
    P("- Eventos: " + ", ".join(f"{k} {v}" for k, v in por.most_common()))
    tf = proy / "_mesa_local" / "tiempos.json"
    if tf.is_file():
        td = json.loads(tf.read_text(encoding="utf-8"))
        P(f"\n## Tiempo activo (estimado): {hms(sum(td.get('fases', {}).values()))}")
        for k, v in sorted(td.get("fases", {}).items(), key=lambda kv: -kv[1]):
            P(f"- {k}: {hms(v)}")
        tomas = sorted(td.get("tomas", {}).items(), key=lambda kv: -kv[1])[:8]
        if tomas:
            P("- Piezas que mas tiempo llevaron: " + ", ".join(f"{k} {hms(v)}" for k, v in tomas))
    # orden real de las fases
    orden = []
    for e in sorted((x for x in ev if x.get("origen") == "web" and x.get("f") and x.get("f") != "global"), key=lambda x: x["ts"]):
        if not orden or orden[-1] != e["f"]:
            orden.append(e["f"])
    P("\n## Orden real en que se visitaron las fases\n" + " -> ".join(orden[:40]) if orden else "")
    # acciones
    clics = collections.Counter((e.get("f", ""), e.get("l", "")) for e in ev if e["e"] == "clic")
    P("\n## Acciones mas usadas (fase · control)")
    L.extend(f"- {k[1]} ({k[0]}): {v}" for k, v in clics.most_common(25))
    nopen = collections.Counter(e.get("l", "") for e in ev if e["e"] == "abrir_pieza")
    P(f"\n- Piezas abiertas: {sum(nopen.values())} (sobre {len(nopen)} distintas)")
    # controles ofrecidos no usados
    ofr = {(e.get("f", ""), e.get("l", "")) for e in ev if e["e"] == "ofrecido"}
    usados = {e.get("l", "") for e in ev if e["e"] in ("clic", "cambio")}
    nousados = collections.defaultdict(list)
    for fase, l in sorted(ofr):
        if fase == "global":
            continue
        if l not in usados and not re.fullmatch(r"[TP]?\d+", l):
            nousados[fase].append(l)
    P("\n## Controles que la mesa ofrecio y NO se tocaron (candidatos a sobrar, o a explicar mejor)")
    for fase, ls in nousados.items():
        P(f"- {fase or 'general'} ({len(ls)}): " + " · ".join(ls[:25]) + (" …" if len(ls) > 25 else ""))
    # guardados
    FONDO = ("escalando", "gen_estado", "gen_error", "lanzado", "nota_estado")
    g_todos = [e for e in ev if e["e"] == "guardado"]
    g = [e for e in g_todos if not set((e.get("campos") or {})) <= set(FONDO)]  # guardados del director; los de fondo (escalado, generacion) se cuentan aparte
    P(f"\n## Guardados de tarjetas del director: {len(g)} (y {len(g_todos) - len(g)} de fondo: escalado y generacion)")
    campos = collections.Counter(k for e in g for k in (e.get("campos") or {}))
    P("- Campos que mas cambian: " + ", ".join(f"{k} {v}" for k, v in campos.most_common(12)))
    ciclos = collections.Counter()
    pedidos = collections.Counter()
    for e in g:
        c = e.get("campos") or {}
        if c.get("estado") == "corregir" or "corregir" in str(c.get("estados_res", "")):
            ciclos[e.get("ruta", "")] += 1
        if c.get("pedir_prompt"):
            pedidos[e.get("ruta", "")] += 1
    if ciclos:
        P("- Ciclos de correccion por pieza (pidio cambios): " + ", ".join(f"{k.replace('items/', '')} x{v}" for k, v in ciclos.most_common(12)))
    if pedidos:
        P("- Prompts pedidos / regenerados por pieza: " + ", ".join(f"{k.replace('items/', '')} x{v}" for k, v in pedidos.most_common(12)))
    saltadas = [e.get("ruta", "").replace("items/", "") for e in g if (e.get("campos") or {}).get("compuerta_saltada")]
    P(f"- Compuertas «lista para prompt» saltadas: {len(saltadas)}" + (" (" + ", ".join(saltadas) + ")" if saltadas else ""))
    # errores
    er = [e for e in ev if e["e"].startswith("error") or e["e"] == "lento"]
    P(f"\n## Errores y lentitud: {len(er)}")
    for k, v in collections.Counter((e["e"], e.get("msg") or e.get("u") or e.get("ruta") or "") for e in er).most_common(15):
        P(f"- {k[0]}: {k[1]} x{v}")
    # notas
    nt = [e for e in ev if e["e"] == "nota"]
    P(f"\n## Notas de uso: {len(nt)}")
    for tipo in ("falta", "sobra", "bug", "idea", "bien"):
        for e in nt:
            if e.get("tipo") == tipo:
                P(f"- [{tipo}] ({e.get('origen', '')} · {f(e['ts'])} · {e.get('f') or e.get('toma') or ''} {e.get('s') or ''}): {e.get('txt')}")
    # scripts de Claude
    sc = collections.Counter(e.get("s", "") for e in ev if e["e"] == "script")
    if sc:
        P("\n## Scripts que lanzo Claude\n" + "\n".join(top(sc, 30)))
    if a.chat:
        rutas = chat_auto(proy) if a.chat == "auto" else [pathlib.Path(a.chat)]
        for r in rutas:
            tools, scripts, tok, n = chat_stats(r)
            P(f"\n## Chat de Claude: {r.name} ({n} peticiones)")
            P("- Tokens: entrada nueva {entrada:,} · caché leída {cache_lectura:,} · caché escrita {cache_escritura:,} · salida {salida:,}".format(**{k: tok[k] for k in ("entrada", "cache_lectura", "cache_escritura", "salida")}))
            P("- Herramientas llamadas: " + ", ".join(f"{k} {v}" for k, v in tools.most_common(12)))
            if scripts:
                P("- Scripts de la mesa lanzados: " + ", ".join(f"{k} {v}" for k, v in scripts.most_common(15)))
    out = proy / "_mesa_local" / "uso" / "INFORME_USO.md"
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\n(Guardado en {out})")


if __name__ == "__main__":
    main()
