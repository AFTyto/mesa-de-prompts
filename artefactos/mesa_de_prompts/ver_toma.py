r"""Mesa de prompts - VER UNA TOMA en ~400-600 tokens, sin abrir la tarjeta entera (una tarjeta de video pesa 6-11k tokens por sus resultados, transcripciones y prompts duplicados).

Que hace: lee _mesa_local/items/V_T##.json y muestra solo lo que hace falta para decidir: titulo, rango, ruta, estado del prompt y del clip, referencias (solo nombres),
frase original y nuestro dialogo, ficha_ia, preguntas y respuestas, correcciones, consideraciones, riesgos, tamano del prompt_final y su inicio, y el ULTIMO resultado.
No muestra los resultados completos, ni transcripciones, ni el prompt entero (para eso: --prompt, o intentos.py T## para el historial).
Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\ver_toma.py T10 [T11 ...] [--prompt] [--interpretacion]
  --prompt          imprime tambien el prompt_final (o prompt_es) entero.
  --interpretacion  imprime la interpretacion antigua (quien/emocion/miradas/manos/camara/inicio/fin) aunque la tarjeta tenga preguntas.
Cuando NO usarlo: para el historial de intentos usa intentos.py; para el plano completo del proyecto usa resumen_planos.py. No modifica nada.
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
import sys


def corto(t, n):
    t = " ".join(str(t or "").split())
    return t if len(t) <= n else t[: n - 1] + "…"


def etapa(it):
    if it.get("reabierta"):
        return "REABIERTA (pediste cambios; clip nuevo sin aprobar)"
    rs = it.get("resultados") or []
    if any(r.get("estado") == "aprobado" for r in rs):
        return "clip aprobado"
    if rs:
        return f"clip {rs[-1].get('estado')} (intento #{rs[-1].get('v')})"
    return "prompt aprobado, sin clip" if it.get("estado") == "aprobado" else f"prompt {it.get('estado') or 'pendiente'}"


def ver(proy, t, a):
    p = proy / "_mesa_local" / "items" / f"V_{t}.json"
    if not p.exists():
        print(f"{t}: no existe la tarjeta")
        return
    it = json.loads(p.read_text(encoding="utf-8"))
    rs = it.get("resultados") or []
    print(f"{t} · {corto(it.get('subtitulo'), 170)}")
    print(f"  {it.get('modelo', '')} · ruta {it.get('ruta', '')} · {it.get('duracion', '')} s · complejidad {it.get('complejidad') or '-'} · {etapa(it)} · {len(rs)} intento(s) · gen: {it.get('gen_estado') or '-'}"
          + (" · PIDE QUE GENERES EL PROMPT" if it.get("pedir_prompt") else ""))
    refs = [pathlib.Path(r["path"]).name for r in it.get("refs") or []]
    if refs:
        print(f"  refs: {', '.join(refs)}")
    if it.get("original_texto"):
        print(f"  original (EN): {corto(it['original_texto'], 200)}")
    if it.get("dialogo"):
        print(f"  dialogo: {corto(' / '.join(it['dialogo']), 260)}")
    if it.get("ficha_ia"):
        print(f"  FICHA IA: {corto(it['ficha_ia'], 1400)}")
    if it.get("intenciones"):
        print(f"  INTENCION [{it.get('intencion_estado') or 'pendiente'}]" + (f" · DUDA: {corto(it['intencion_duda'], 200)}" if it.get("intencion_duda") else ""))
        e = it.get("intencion_escena") or {}
        if e:
            print(f"    ESCENA: pasa {corto(e.get('que_pasa'), 120)} | sirve {corto(e.get('para_que'), 100)} | tono {corto(e.get('tono'), 80)}")
        for x in it["intenciones"]:
            print(f"    {x.get('actor')}: quiere {corto(x.get('quiere'), 80)} | siente {corto(x.get('siente'), 80)} | hace {corto(x.get('hace'), 80)} | cambia {corto(x.get('cambia'), 60)}")
        for x in (it.get("intenciones_log") or [])[-3:]:
            print(f"    corregida ({', '.join(x.get('tipo') or []) or 'sin tipo'}): {', '.join(x.get('campos') or [])} · {corto(x.get('nota'), 120)}")
    pr, rp = it.get("preguntas") or [], it.get("respuestas") or {}
    for q in pr:
        print(f"  P {q['id']}: {corto(q['q'], 180)}\n    R: {corto(rp.get(q['id']), 220) or '(sin responder)'}")
    if not pr and (a.interpretacion or it.get("interpretacion")) and isinstance(it.get("interpretacion"), dict):
        for k, v in it["interpretacion"].items():
            print(f"  interp.{k}: {corto(v, 160)}")
    for k, lab in (("correcciones", "correcciones del director"), ("consideraciones", "consideraciones"), ("nota_estado", "nota del estado"), ("riesgos", "riesgos")):
        if it.get(k):
            print(f"  {lab}: {corto(it[k], 300)}")
    pf = (it.get("prompt_final") or "").strip()
    base = pf or (it.get("prompt_es") or "").strip()
    print(f"  prompt {'FINAL' if pf else '(prompt_es, sin prompt_final)'}: {len(base)} car. (~{round(len(base) / 3.6)} tok) · empieza: {corto(base, 130)}")
    if rs:
        r = rs[-1]
        print(f"  ultimo resultado: #{r.get('v')} [{r.get('estado')}] {r.get('via', '')} {r.get('res', '')} · {corto(r.get('nota'), 240)}")
    if a.prompt:
        print("  --- prompt completo ---\n" + base)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tomas", nargs="+")
    ap.add_argument("--prompt", action="store_true")
    ap.add_argument("--interpretacion", action="store_true")
    a = ap.parse_args()
    proy = pathlib.Path(".").resolve()
    if not (proy / "_mesa_local" / "items").exists():
        sys.exit(f"{proy} no tiene _mesa_local/items (¿estas en la carpeta del proyecto?)")
    for t in a.tomas:
        ver(proy, t.upper(), a)


if __name__ == "__main__":
    main()
