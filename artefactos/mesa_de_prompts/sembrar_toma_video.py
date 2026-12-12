r"""Mesa de prompts - siembra la tarjeta de una toma de VIDEO (fase 8) a partir de un spec que escribe Claude (su interpretacion, riesgos y prompt).
Rellena solo lo mecanico: tiempos, clip original, tira, frame inicial aprobado, ultimo fotograma, texto original (ingles) y nuestro dialogo.

Uso (desde trabajo/videos/<Vxx>/, con cortes_premiere.json, mapa_guion_cortes.json y CLIPS/ preparados con preparar_clips.py):
    python <repo>\herramientas\artefactos\mesa_de_prompts\sembrar_toma_video.py --toma 1 [--forzar]
    python ...\sembrar_toma_video.py --todas        (siembra todos los specs de _mesa_local/seed_video/ que aun no tengan tarjeta aprobada o con resultados)
Lee _mesa_local/seed_video/T<nn>.json (campos: escena, quienes, complejidad (simple|media|alta), duracion, ruta, ruta_motivo, refs [[ruta, nota]],
interpretacion {...}, riesgos, prompt_es, frame_inicial opcional, union opcional [44, 45] para cortes falsos que son un solo plano, extra opcional)
y escribe _mesa_local/items/V_T<nn>.json. No pisa una tarjeta con resultados o aprobada salvo --forzar.
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import json
import os
import pathlib
import re
import tempfile

ap = argparse.ArgumentParser()
ap.add_argument("--toma", type=int)
ap.add_argument("--todas", action="store_true")
ap.add_argument("--forzar", action="store_true")
a = ap.parse_args()
raiz = pathlib.Path(".")
cortes = json.load(open("cortes_premiere.json", encoding="utf-8"))
INI = cortes["inicios"]
FIN = INI[1:] + [cortes["fin"]]
mapa = {c["corte"]: c for c in json.load(open("mapa_guion_cortes.json", encoding="utf-8"))}


def sembrar(n, forzar):
    t = f"T{n:02d}"
    sp = raiz / "_mesa_local" / "seed_video" / f"{t}.json"
    spec = json.loads(sp.read_text(encoding="utf-8"))
    union = spec.get("union") or [n]
    ini, fin = INI[union[0] - 1], FIN[union[-1] - 1]
    nombre_clip = t if len(union) == 1 else f"T{union[0]:02d}_{union[-1]:02d}"
    titulo = t if len(union) == 1 else f"T{union[0]:02d}+T{union[-1]:02d}"
    lineas, ingles = [], []
    for c in union:
        for f in mapa.get(f"T{c:02d}", {}).get("frases", []):
            for x in f["nuestro"]:
                if x not in lineas:
                    lineas.append(x)
            if f["original"] not in ingles:
                ingles.append(f["original"])
    dst = raiz / "_mesa_local" / "items" / f"V_{t}.json"
    if dst.exists() and not forzar:   # nunca se pisa una tarjeta existente (Anton puede haber editado su acting): solo con --forzar
        return f"{dst.name}: ya existe (no se pisa; usa --forzar si de verdad quieres sustituirla)"
    item = {
        "fase": "video", "orden": n, "titulo": titulo,
        "subtitulo": f"{spec.get('escena', '')} · {ini:.1f}-{fin:.1f} s ({fin - ini:.1f} s) · {spec.get('quienes', '')}".strip(" ·"),
        "rango": f"{ini:.1f}-{fin:.1f} s", "modelo": "Omni 1.2 Flash", "formato": "9:16 · audio nativo",
        "complejidad": spec.get("complejidad", ""),
        "clip_original": f"CLIPS/orig/{nombre_clip}.mp4", "tira": f"CLIPS/tira/{nombre_clip}.jpg",
        "frame_inicial": spec.get("frame_inicial", f"TOMAS/APROBADAS/{t}.png"), "final_orig": f"STILLS/finales/{nombre_clip}.png",
        "original_texto": " ".join(ingles), "dialogo": lineas,
        "duracion": spec["duracion"], "ruta": spec.get("ruta", "api360"), "ruta_motivo": spec.get("ruta_motivo", ""),
        "modo_frames": "inicial", "interpretacion": spec["interpretacion"], "correcciones": "", "riesgos": spec.get("riesgos", ""),
        "prompt_es": spec["prompt_es"], "consideraciones": "", "aditivos": [],
        "refs": [{"path": r[0], "nota": r[1]} for r in spec["refs"]],
        "estado": "pendiente", "nota_estado": "", "resultados": [],
    }
    item.update(spec.get("extra", {}))
    if dst.exists():   # con --forzar se preserva lo que aportaron el director y los visores IA (v0.1.1)
        try:
            viejo = json.loads(dst.read_text(encoding="utf-8"))
            for k in ("ficha_ia", "correcciones", "preguntas", "respuestas", "prompt_final", "pedir_prompt", "consideraciones"):
                if viejo.get(k) not in (None, "", [], {}, 0):
                    item[k] = viejo[k]
        except Exception:
            pass
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(dst.parent), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(item, f, ensure_ascii=False, indent=2)
    os.replace(tmp, dst)
    return f"{dst.name} sembrada; {len(item['prompt_es'])} caracteres; {item['duracion']} s; {item['ruta']}; complejidad {item['complejidad'] or '-'}"


if a.todas:
    for sp in sorted((raiz / "_mesa_local" / "seed_video").glob("T*.json")):
        m = re.fullmatch(r"T(\d+)\.json", sp.name)
        if m:
            print(sembrar(int(m.group(1)), a.forzar))
elif a.toma:
    print(sembrar(a.toma, a.forzar))
else:
    ap.error("indica --toma N o --todas")
