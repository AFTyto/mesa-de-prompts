r"""Mesa de prompts - MAPA DE PLANOS en una pagina HTML, SIN Pillow (solo libreria estandar). Un plano por tarjeta: su fotograma del original, sus tiempos
y duracion, y las frases (original en ingles + nuestra en español, con quien habla). Sale de cortes_premiere.json, mapa_guion_cortes.json y una carpeta de fotogramas.

Uso (desde trabajo/videos/<Vxx>/):
    python <repo>\herramientas\artefactos\mesa_de_prompts\mapa_html.py [--carpeta STILLS/inicios] [--patron "T{n:02d}.jpg"] [--titulo "V569 - mapa de planos"] [--salida MAPA_PLANOS_ORIGINAL.html]
Se ve en http://127.0.0.1:8765/<salida> con la mesa abierta.
"""
import argparse
import html
import json
import pathlib

ap = argparse.ArgumentParser()
ap.add_argument("--carpeta", default="STILLS/inicios")
ap.add_argument("--patron", default="T{n:02d}.jpg")
ap.add_argument("--titulo", default="")
ap.add_argument("--salida", default="MAPA_PLANOS_ORIGINAL.html")
a = ap.parse_args()

c = json.loads(pathlib.Path("cortes_premiere.json").read_text(encoding="utf-8"))
INI = c["inicios"]
FIN = INI[1:] + [c["fin"]]
mapa = {x["corte"]: x for x in json.loads(pathlib.Path("mapa_guion_cortes.json").read_text(encoding="utf-8"))}
titulo = a.titulo or json.loads(pathlib.Path("_mesa_local/config/proyecto.json").read_text(encoding="utf-8")).get("titulo", "") + " - mapa de planos"


def mmss(s):
    return f"{int(s // 60)}:{s % 60:04.1f}"


tarjetas = []
for i, (ini, fin) in enumerate(zip(INI, FIN), 1):
    t = f"T{i:02d}"
    img = (pathlib.Path(a.carpeta) / a.patron.format(n=i)).as_posix()
    fr = mapa.get(t, {}).get("frases", [])
    if fr:
        txt = "".join(f"<p><span class='en'>{html.escape(f['original'])}</span><br>{html.escape(' / '.join(f['nuestro']))}</p>" for f in fr)
    else:
        txt = "<p class='mudo'>sin dialogo</p>"
    nota = mapa.get(t, {}).get("nota", "")
    if nota:
        txt += f"<p class='nota'>{html.escape(nota)}</p>"
    tarjetas.append(f"<div class='t'><img loading='lazy' src='{html.escape(img)}'><div class='c'><b>{t}</b> <span>{mmss(ini)} - {mmss(fin)} · {fin - ini:.1f} s</span>{txt}</div></div>")

doc = f"""<!doctype html><meta charset='utf-8'><title>{html.escape(titulo)}</title>
<style>body{{font:14px system-ui,sans-serif;margin:16px;background:#f2f4f0;color:#16201c}}h1{{font-size:22px}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:14px}}.t{{background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 1px 4px #0002}}
.t img{{width:100%;aspect-ratio:9/16;object-fit:cover;display:block;background:#ccc}}.c{{padding:8px 10px}}.c b{{font-size:17px}}.c span{{color:#667;font-size:12px}}
.c p{{margin:6px 0 0}}.en{{color:#667;font-size:12px}}.mudo{{color:#999;font-style:italic}}.nota{{background:#fff3c4;border-radius:6px;padding:6px 8px;font-size:12px}}</style>
<h1>{html.escape(titulo)} ({len(INI)} planos)</h1><div class='g'>{''.join(tarjetas)}</div>"""
pathlib.Path(a.salida).write_text(doc, encoding="utf-8")
print(a.salida, len(INI), "planos")
