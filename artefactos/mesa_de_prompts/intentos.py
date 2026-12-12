r"""Mesa de prompts - REGISTRO DE INTENTOS de una toma: que se probo, que cambio de un intento a otro, que dijo el director y que fallo. Para reintentar sin releer los resultados.

Que hace: lee los resultados de la tarjeta V_T##.json (cada intento guarda su prompt, nota del director, via, coste) y muestra UNA linea o dos por intento, con lo que cambio el
prompt respecto al intento anterior (frases anadidas y quitadas, calculadas solo). Tu diagnostico (categoria del fallo, el cambio que hiciste, la leccion) se anota aparte con --anotar
y queda en la tarjeta (campo intentos_notas); la mesa lo pinta en el bloque "Intentos" de la tarjeta.
Antes de reintentar una toma: ejecuta esto, NO abras los resultados completos. No repitas un cambio que ya fallo; cambia UNA sola cosa por intento.
Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\intentos.py T04              # registro de la toma
    python <repo>\herramientas\artefactos\mesa_de_prompts\intentos.py T04 --anotar 3 --fallo continuidad --cambio "..." --leccion "..."
    python <repo>\herramientas\artefactos\mesa_de_prompts\intentos.py --todo           # resumen del proyecto: tomas con 2+ intentos
Categorias de fallo (lista cerrada): objeto, mirada, voz, camara, corte, continuidad, moderacion, texto, acting, producto, otro.
Cuando NO usarlo: para ver el clip o el prompt completo (abre la tarjeta o el resultado). No genera nada ni gasta.
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import json
import pathlib
import re
import sys

CATS = ["objeto", "mirada", "voz", "camara", "corte", "continuidad", "moderacion", "texto", "acting", "producto", "otro"]


def frases(t):
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n+", t or "") if x.strip()]


def diff(prev, cur):
    a, b = frases(prev), frases(cur)
    sa, sb = set(a), set(b)
    return [x for x in b if x not in sa], [x for x in a if x not in sb]


def corto(t, n):
    t = " ".join(str(t or "").split())
    return t if len(t) <= n else t[: n - 1] + "…"


def cargar(proy, t):
    p = proy / "_mesa_local" / "items" / f"V_{t}.json"
    if not p.exists():
        sys.exit(f"no existe la tarjeta {p.name}")
    return p, json.loads(p.read_text(encoding="utf-8"))


def mostrar(t, it):
    rs = it.get("resultados") or []
    notas = it.get("intentos_notas") or {}
    print(f"{t} · {len(rs)} intento(s) · estado de la tarjeta: {it.get('estado')}")
    prev = None
    for i, r in enumerate(rs, 1):
        v = r.get("v", i)
        n = notas.get(str(v), {})
        coste = f" ${r['coste_usd']:.2f}" if isinstance(r.get("coste_usd"), (int, float)) else ""
        print(f"- #{v} [{r.get('estado')}] {r.get('via', '')} {r.get('res', '')}{coste} {str(r.get('fecha', ''))[:10]}")
        if r.get("nota"):
            print(f"    director/QC: {corto(r['nota'], 220)}")
        if prev is not None and r.get("prompt") is not None:
            mas, menos = diff(prev, r.get("prompt"))
            if mas or menos:
                print(f"    cambio de prompt: +{len(mas)} / -{len(menos)} frases")
                for x in mas[:3]:
                    print(f"      + {corto(x, 110)}")
                for x in menos[:3]:
                    print(f"      - {corto(x, 110)}")
            else:
                print("    prompt IDENTICO al anterior (reintento sin cambios)")
        if n:
            print(f"    diagnostico: fallo={n.get('fallo', '?')} | cambie: {corto(n.get('cambio'), 160)} | leccion: {corto(n.get('leccion'), 160)}")
        prev = r.get("prompt", prev)
    sin = [r.get("v") for r in rs if r.get("estado") in ("corregir",) and str(r.get("v")) not in notas]
    if sin:
        print(f"  Sin diagnostico anotado: #{', #'.join(str(x) for x in sin)} (usa --anotar)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("toma", nargs="?")
    ap.add_argument("--todo", action="store_true")
    ap.add_argument("--anotar", type=int, metavar="N", help="numero de intento (#v) al que se anota el diagnostico")
    ap.add_argument("--fallo", choices=CATS)
    ap.add_argument("--cambio")
    ap.add_argument("--leccion")
    a = ap.parse_args()
    proy = pathlib.Path(".").resolve()
    if not (proy / "_mesa_local" / "items").exists():
        sys.exit(f"{proy} no tiene _mesa_local/items (¿estas en la carpeta del proyecto?)")
    if a.todo:
        filas = []
        for p in sorted((proy / "_mesa_local" / "items").glob("V_T*.json")):
            it = json.loads(p.read_text(encoding="utf-8"))
            n = len(it.get("resultados") or [])
            if n >= 2:
                filas.append((n, p.stem[2:], it.get("estado"), len(it.get("intentos_notas") or {})))
        for n, t, e, k in sorted(filas, reverse=True):
            print(f"{t}: {n} intentos, tarjeta {e}, {k} diagnosticos anotados")
        print(f"({len(filas)} tomas con 2+ intentos)")
        return
    if not a.toma:
        sys.exit("indica T## o --todo")
    t = a.toma.upper()
    p, it = cargar(proy, t)
    if a.anotar is not None:
        if not any(str(r.get("v")) == str(a.anotar) for r in it.get("resultados") or []):
            sys.exit(f"{t} no tiene el intento #{a.anotar}")
        if not (a.fallo or a.cambio or a.leccion):
            sys.exit("anota al menos --fallo, --cambio o --leccion")
        notas = it.setdefault("intentos_notas", {})
        n = notas.setdefault(str(a.anotar), {})
        for k, v in (("fallo", a.fallo), ("cambio", a.cambio), ("leccion", a.leccion)):
            if v:
                n[k] = v
        p.write_text(json.dumps(it, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"anotado en {t} #{a.anotar}")
    mostrar(t, it)


if __name__ == "__main__":
    main()
