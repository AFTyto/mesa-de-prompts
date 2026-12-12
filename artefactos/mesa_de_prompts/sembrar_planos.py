r"""Mesa de prompts - siembra (o actualiza) las tarjetas de PLANOS LIMPIOS (fase `limpios`) y de PAQUETE EN LOS PLANOS (fase `paqplanos`)
a partir de lo que hay en disco. Idempotente: puede repetirse; conserva el estado y la nota de cada resultado ya registrado.

Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json y mapa_guion_cortes.json):
    python <repo>\herramientas\artefactos\mesa_de_prompts\sembrar_planos.py --paquete 1 5 6 7 8 11 12 13 \
        --aprobados T08:4 --descartar-v 1 --prompts 1=prompt_paquete.txt 2=prompt_paquete_t08.txt 4=prompt_paquete_t08_v4.txt
Lee TOMAS/LIMPIOS/T<nn>_limpio_v<v>.png y TOMAS/PAQUETE/T<nn>_paq_v<v>.png. Fotograma original: STILLS/inicios/T<nn>.jpg.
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

ap = argparse.ArgumentParser()
ap.add_argument("--paquete", nargs="*", type=int, default=[], help="planos con paquete (fase paqplanos)")
ap.add_argument("--aprobados", nargs="*", default=[], help="T08:4 = el resultado v4 de T08 va aprobado (solo al crearlo)")
ap.add_argument("--descartar-v", nargs="*", type=int, default=[], help="versiones que se marcan 'corregir' al crearlas (p. ej. 1)")
ap.add_argument("--prompts", nargs="*", default=[], help="v=archivo.txt: prompt enviado en cada version")
ap.add_argument("--guia", default="", help="ruta (relativa al proyecto o a media) de la imagen guia del paquete, para las refs")
a = ap.parse_args()

ITEMS = pathlib.Path("_mesa_local/items")
ITEMS.mkdir(parents=True, exist_ok=True)
c = json.load(open("cortes_premiere.json", encoding="utf-8"))
INI = c["inicios"]
FIN = INI[1:] + [c["fin"]]
mapa = {x["corte"]: x for x in json.load(open("mapa_guion_cortes.json", encoding="utf-8"))}
prompts = {}
for p in a.prompts:
    v, f = p.split("=", 1)
    prompts[int(v)] = pathlib.Path(f).read_text(encoding="utf-8").strip()
aprob = {tuple(x.split(":")) for x in a.aprobados}


def cargar(p):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def resultados(carpeta, patron, t, previos):
    out = []
    ant = {r["path"]: r for r in (previos or [])}
    for f in sorted(pathlib.Path(carpeta).glob(patron.format(t=t, v="*"))):
        m = re.search(r"_v(\d+)\.png$", f.name)
        if not m:
            continue
        v = int(m.group(1))
        path = f.as_posix()
        r = ant.get(path) or {"path": path, "v": v, "origen": "prompt", "nota": "",
                              "estado": "aprobado" if (t, str(v)) in aprob else ("corregir" if v in a.descartar_v else "pendiente")}
        if "prompt" not in r or not r["prompt"]:
            r["prompt"] = prompts.get(v, "")
        out.append(r)
    return sorted(out, key=lambda r: r["v"])


def guardar(id_, doc):
    (ITEMS / f"{id_}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")


n = len(INI)
for i in range(1, n + 1):
    t = f"T{i:02d}"
    frases = " / ".join(x for f in mapa.get(t, {}).get("frases", []) for x in f["nuestro"]) or "(sin frase)"
    seg = f"{INI[i-1]:.1f}-{FIN[i-1]:.1f} s ({FIN[i-1]-INI[i-1]:.1f} s) · {frases}"
    ref_orig = {"path": f"STILLS/inicios/{t}.jpg", "nota": f"Fotograma original de {t}."}
    # fase limpios
    id_l = f"L_{t}"
    prev = cargar(ITEMS / f"{id_l}.json") or {}
    doc = {"aditivos": [], "consideraciones": "", "depende": None, "estado": prev.get("estado", "pendiente"), "fase": "limpios",
           "formato": "9:16 · 2K · quitar subtítulos, contador y etiquetas", "modelo": "Nano Banana 2.1", "modo": "nuevo",
           "nota_estado": prev.get("nota_estado", ""), "orden": i,
           "prompt_es": "Elimina de la imagen todos los textos superpuestos: el subtítulo blanco de la parte inferior, el rótulo rojo «STOCK LEFT» con su número, y las etiquetas amarilla y verde de oferta de la parte superior. Reconstruye con naturalidad lo que había detrás de cada texto. No cambies nada más: mismas personas, misma expresión, misma luz, mismo encuadre y mismos objetos, incluidos los logotipos de la ropa y del paquete.",
           "refs": [ref_orig], "subtitulo": f"{t} · {seg}", "titulo": t,
           "resultados": resultados("TOMAS/LIMPIOS", "T{t}_limpio_v{v}.png".replace("T{t}", "{t}"), t, prev.get("resultados"))}
    guardar(id_l, doc)
    # fase paqplanos
    if i in a.paquete:
        id_p = f"P_{t}"
        prev = cargar(ITEMS / f"{id_p}.json") or {}
        refs = [{"path": f"TOMAS/LIMPIOS/{t}_limpio_v1.png", "nota": f"Imagen 1: {t} limpio (entrada de la pasada 1)."}]
        if a.guia:
            refs.append({"path": a.guia, "nota": "Imagen 2: guía del paquete ya integrado en una oficina (estándar de la sesión)."})
        doc = {"aditivos": [], "consideraciones": "", "depende": f"L_{t}", "estado": prev.get("estado", "aprobado" if t == "T08" else "pendiente"),
               "fase": "paqplanos",
               "formato": "9:16 · 2K · fotograma completo, sin recortes · 2 pasadas",
               "modelo": "Nano Banana 2.1", "modo": "nuevo", "nota_estado": prev.get("nota_estado", ""), "orden": i,
               "prompt_es": prompts.get(2, prompts.get(1, "")), "refs": refs,
               "subtitulo": f"{t} · {seg}. Pasada 1 (v2): paquete con la guía. Pasada 2 (v4): retoque de desenfoque y grano con el original.",
               "titulo": f"{t} · paquete",
               "resultados": resultados("TOMAS/PAQUETE", "{t}_paq_v{v}.png", t, prev.get("resultados"))}
        guardar(id_p, doc)
print("sembradas", n, "tarjetas de planos limpios y", len(a.paquete), "de paquete")
