r"""Mesa de prompts - RESUMEN DE PLANOS del proyecto: una linea por toma (~50 tokens x 100 tomas = ~5k) para leer UNA vez el plano completo, sin imagenes ni tarjetas.

Que hace: recorre las tarjetas de video (_mesa_local/items/V_T*.json) y escribe una linea por toma: numero, tiempo, escena, quien y que pasa, dialogo y en que etapa va
(prompt pendiente / aprobado, clip por revisar / corregir / aprobado, numero de intentos). Lo guarda en _mesa_local/RESUMEN_PLANOS.md (para releer tras una compactacion del chat) y
lo imprime. Lee una vez al empezar el chat y de nuevo tras compactar; para el detalle de una toma usa ver_toma.py.
Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\resumen_planos.py [--solo-escritura] [--desde T10 --hasta T20]
  --solo-escritura  guarda el fichero sin imprimir. --desde/--hasta  recorta el rango impreso (el fichero siempre lleva todas).
Cuando NO usarlo: para ver una toma concreta (ver_toma.py) ni para el historial de reintentos (intentos.py). No modifica las tarjetas ni genera nada.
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


def corto(t, n):
    t = " ".join(str(t or "").split())
    return t if len(t) <= n else t[: n - 1] + "…"


def num(t):
    m = re.search(r"(\d+)", t)
    return int(m.group(1)) if m else 0


def etapa(it):
    if it.get("reabierta"):
        return "REABIERTA (cambios pedidos en toma terminada)"
    rs = it.get("resultados") or []
    if any(r.get("estado") == "aprobado" for r in rs):
        return "CLIP OK"
    if rs:
        e = {"pendiente": "clip por revisar", "corregir": "clip a corregir"}.get(rs[-1].get("estado"), "clip " + str(rs[-1].get("estado")))
        return f"{e} ({len(rs)} int.)"
    return "prompt OK" if it.get("estado") == "aprobado" else "prompt pendiente"


def linea(it):
    t = it.get("titulo", "?")
    sub = [x.strip() for x in str(it.get("subtitulo") or "").split(" · ")]
    escena = sub[0] if sub else ""
    rango = re.sub(r"^.*? · (\d[\d.]*-[\d.]+ s \([\d.]+ s\)).*$", r"\1", str(it.get("subtitulo") or "")) if len(sub) > 2 else it.get("rango", "")
    quien = sub[2] if len(sub) > 2 else (sub[-1] if sub else "")
    dlg = " / ".join(it.get("dialogo") or [])
    d = f' | "{corto(dlg, 90)}"' if dlg else " | (sin diálogo)"
    return f"{t} | {rango} | {escena} | {corto(quien, 130)}{d} | {etapa(it)}" + (" | FICHA IA" if it.get("ficha_ia") else "")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--solo-escritura", action="store_true")
    ap.add_argument("--desde")
    ap.add_argument("--hasta")
    a = ap.parse_args()
    proy = pathlib.Path(".").resolve()
    carp = proy / "_mesa_local" / "items"
    if not carp.exists():
        sys.exit(f"{proy} no tiene _mesa_local/items (¿estas en la carpeta del proyecto?)")
    its = [json.loads(p.read_text(encoding="utf-8")) for p in carp.glob("V_T*.json")]
    its = sorted((i for i in its if i.get("fase") == "video"), key=lambda i: (num(str(i.get("titulo"))), str(i.get("titulo"))))
    cab = f"RESUMEN DE PLANOS {proy.name} · {len(its)} tomas · una linea por toma (T## | tiempo | escena | quién y qué pasa | diálogo | etapa). Detalle: ver_toma.py T##."
    cuerpo = [linea(i) for i in its]
    (proy / "_mesa_local" / "RESUMEN_PLANOS.md").write_text(cab + "\n" + "\n".join(cuerpo) + "\n", encoding="utf-8")
    if a.solo_escritura:
        print(f"escrito _mesa_local/RESUMEN_PLANOS.md ({len(its)} tomas, ~{round(len(chr(10).join(cuerpo)) / 3.6)} tok)")
        return
    lo, hi = num(a.desde or "0"), num(a.hasta or "9999")
    print(cab)
    for i, l in zip(its, cuerpo):
        if lo <= num(str(i.get("titulo"))) <= hi:
            print(l)
    print(f"(~{round(len(chr(10).join(cuerpo)) / 3.6)} tok en total; guardado en _mesa_local/RESUMEN_PLANOS.md)")


if __name__ == "__main__":
    main()
