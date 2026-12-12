r"""Mesa de prompts - aprende de lo que Anton APRUEBA o pide corregir: cruza, en todos los proyectos con mesa, las transcripciones por palabra de los clips (campo `stt` de cada resultado,
ver transcribir_tomas.py) con el veredicto (aprobado / corregir) y saca que rasgos del AUDIO se parecen a lo que aprueba: ritmo (palabras/s), pausas, cuando empieza a hablar, margen al final,
alucinaciones, frases que faltan, largo del dialogo, duracion del clip.
Es una guia para que Claude escriba mejores prompts y una nota orientativa por toma; NO sustituye la revision visual del director (acting, mirada, voz y fisica no se miden aqui).

Uso (desde cualquier carpeta; mira los proyectos hermanos de trabajo/videos/ con _mesa_local):
  python <repo>/herramientas/artefactos/mesa_de_prompts/aprender_criterios.py [--proyectos V565,V623] [--recalcular]
Salida: criterios_aprendidos.json (tablas por rasgo) y criterios_aprendidos.md (informe legible) junto a este script.
HALLAZGO (30 nov 2026, 139 clips de V565 y V623): los rasgos del AUDIO NO predicen si Anton aprueba (validacion cruzada dejando uno fuera: AUC 0,32, peor que el azar), asi que NO se pone nota por toma.
Lo que si ensena el informe son los MOTIVOS de las correcciones (notas de Anton), que son visuales y de acting: se usan para escribir mejores prompts."""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import json
import math
import pathlib
import re
import sys

AQUI = pathlib.Path(__file__).resolve().parent
VIDEOS = AQUI.parents[2] / "trabajo" / "videos"
RASGOS = {
    "ritmo": ("palabras por segundo (de la primera a la ultima palabra)", [1.4, 1.9, 2.4]),
    "pausa_max": ("pausa mas larga entre dos palabras (s)", [0.4, 0.8, 1.4]),
    "inicio": ("segundo en que suena la primera palabra", [0.3, 0.8]),
    "margen_fin": ("segundos libres entre la ultima palabra y el final del clip", [0.25, 1.0]),
    "palabras": ("palabras del dialogo de la toma", [8, 16]),
    "dur": ("duracion del clip (s)", [6, 10]),
    "sobran": ("alucinaciones (tramos de 3+ palabras que sobran)", [1]),
    "completo": ("el dialogo suena completo", [1]),
}


def tramo(x, cortes):
    for i, c in enumerate(cortes):
        if x < c:
            return i
    return len(cortes)


def filas(proyectos):
    out = []
    for pr in proyectos:
        it = pr / "_mesa_local" / "items"
        if not it.is_dir():
            continue
        for f in sorted(it.glob("V_T*.json")):
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            palabras = sum(len(re.findall(r"\w+", str(x).split(":", 1)[-1])) for x in (d.get("dialogo") or []))
            for k, r in enumerate(d.get("resultados", [])):
                s = r.get("stt")
                if not s or r.get("estado") not in ("aprobado", "corregir"):
                    continue
                out.append({"proy": pr.name, "item": f.stem, "v": r.get("v"), "aprobado": r["estado"] == "aprobado", "primera": k == 0,
                            "ritmo": s.get("ritmo"), "pausa_max": s.get("pausa_max"), "inicio": s.get("inicio"),
                            "margen_fin": (s["dur"] - s["fin"]) if s.get("dur") is not None and s.get("fin") is not None else None,
                            "palabras": palabras, "dur": s.get("dur"), "sobran": len(s.get("sobran") or []), "completo": 1 if s.get("ok") else 0,
                            "complejidad": d.get("complejidad")})
    return out


def tablas(rows):
    base = sum(r["aprobado"] for r in rows) / len(rows)
    t = {"n": len(rows), "base": round(base, 3), "rasgos": {}}
    for nom, (desc, cortes) in RASGOS.items():
        cub = {}
        for r in rows:
            v = r.get(nom)
            if v is None:
                continue
            i = tramo(v, cortes)
            c = cub.setdefault(i, [0, 0])
            c[0] += 1
            c[1] += 1 if r["aprobado"] else 0
        t["rasgos"][nom] = {"desc": desc, "cortes": cortes, "tramos": {str(i): {"n": n, "aprobados": a, "tasa": round((a + base * 2) / (n + 2), 3)} for i, (n, a) in sorted(cub.items())}}
    return t


def etiqueta(nom, i, cortes):
    lo = None if i == 0 else cortes[i - 1]
    hi = None if i >= len(cortes) else cortes[i]
    if lo is None:
        return f"< {hi}"
    if hi is None:
        return f">= {lo}"
    return f"{lo} - {hi}"


MOTIVOS = {
    "emocion / intensidad (la emocion constante desde el primer fotograma, furia, desesperacion, suplica)": r"enojad|furi|rojo|desesper|grit|raspos|emoci|supli|arrepent|fingid|acting|sorpr",
    "accion mientras habla / accion de la referencia (objetos, manos)": r"accion|agarr|sacud|tira|pesa|paquete|mano|soltar|dejar",
    "ritmo (muy lento, mmas rapido, pausas que no van)": r"rapid|lento|pausa|despacio|tard",
    "mirada (hacia donde mira, a camara)": r"mirando|mirada|camara|ojos|izquierda|derecha",
    "audio alucinado o cortado al final": r"alucin|al final|se corta|falla al final",
    "voz (timbre, acento)": r"\bvoz\b|acento|timbre",
    "continuidad y frame (frame base, ropa, fondo, personajes que sobran, subtitulos)": r"frame|desaparece|mecero|pared|subtitul|ropa|swap|cara|camiseta",
    "dialogo incorrecto o incompleto": r"dialogo|guion|frase|palabra",
}


def motivos(proyectos):
    import unicodedata
    out = {k: [] for k in MOTIVOS}
    total = 0
    for pr in proyectos:
        for f in sorted((pr / "_mesa_local" / "items").glob("V_T*.json")):
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            for r in d.get("resultados", []):
                n = str(r.get("nota") or "")
                if r.get("estado") != "corregir" or not n or n.startswith(("QC automático", "Hecha por Anton")):
                    continue
                total += 1
                nn = "".join(c for c in unicodedata.normalize("NFD", n.lower()) if unicodedata.category(c) != "Mn")
                for k, rx in MOTIVOS.items():
                    if re.search(rx, nn):
                        out[k].append(f"{pr.name} {d.get('titulo', f.stem)} v{r.get('v')}: {n[:170].strip()}")
    return total, out


def informe(rows, t):
    L = ["# Criterios aprendidos de lo que Anton aprueba (solo AUDIO)", "",
         f"Base: {t['n']} clips con veredicto ({', '.join(sorted({r['proy'] for r in rows}))}); {int(100 * t['base'])} % aprobados. "
         "Los rasgos son del audio transcrito; el acting, la mirada, la fisica y la voz los juzga el director a ojo y no entran aqui.", ""]
    for nom, info in t["rasgos"].items():
        L.append(f"## {info['desc']}")
        for i, tr in info["tramos"].items():
            L.append(f"- {etiqueta(nom, int(i), info['cortes'])}: {tr['n']} clips, {int(100 * tr['tasa'])} % aprobados")
        L.append("")
    tot, mot = motivos(sorted({AQUI.parents[2] / "trabajo" / "videos" / r["proy"] for r in rows}))
    L.append(f"## Por que corrige Anton (notas de {tot} correcciones; una nota puede caer en varios motivos)")
    for k, v in sorted(mot.items(), key=lambda kv: -len(kv[1])):
        L.append(f"- {k}: {len(v)}")
        for ej in v[:2]:
            L.append(f"    · {ej}")
    L.append("")
    pr = [r for r in rows if r["primera"]]
    if pr:
        L.append(f"Aprobados a la primera (v1): {int(100 * sum(r['aprobado'] for r in pr) / len(pr))} % de {len(pr)} primeras versiones.")
    return "\n".join(L)


def main():
    nombres = None
    if "--proyectos" in sys.argv:
        nombres = sys.argv[sys.argv.index("--proyectos") + 1].split(",")
    proys = [p for p in sorted(VIDEOS.iterdir()) if (p / "_mesa_local" / "items").is_dir() and (not nombres or p.name in nombres)]
    rows = filas(proys)
    if len(rows) < 10:
        print(f"Solo {len(rows)} clips con transcripcion y veredicto: transcribe primero (transcribir_tomas.py --todo).")
        return
    t = tablas(rows)
    (AQUI / "criterios_aprendidos.json").write_text(json.dumps(t, ensure_ascii=False, indent=1), encoding="utf-8")
    (AQUI / "criterios_aprendidos.md").write_text(informe(rows, t), encoding="utf-8")
    print(informe(rows, t))


if __name__ == "__main__":
    main()
