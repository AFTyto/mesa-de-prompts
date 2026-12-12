r"""Mesa de prompts - ADITIVOS («Extras» en la pantalla): frases que se anaden al final de un prompt.

Cada aditivo puede llevar, ademas de `id` y `texto`:
  nombre  nombre corto para el boton (el texto completo sale al pasar el raton y va en el prompt)
  fases   fases en las que se OFRECE en la lista de Extras (si no tiene, se ofrece en todas)
  auto    fases en las que se AÑADE SOLO a todo prompt, sin que nadie lo marque (una tarjeta puede quitarlos con `sin_auto: true`)
Esos datos viven en plantilla_proyecto/_mesa_local/config/aditivos.json; los proyectos antiguos (que tienen su propia copia sin esos campos) los reciben por id al cargar.
Lo usan la web (via /api/state), generar_tomas.py, construir_jobs.py y preparar_manuales.py: asi el prompt que ves es el que se envia."""
import json
import pathlib

PLANTILLA = pathlib.Path(__file__).resolve().parent / "plantilla_proyecto" / "_mesa_local" / "config" / "aditivos.json"


def _lista(p):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8-sig")).get("lista", [])
    except Exception:
        return []


def fusionar(lista):
    """Anade nombre/fases/auto de la plantilla a los aditivos de un proyecto, por id (sin pisar lo que el proyecto ya defina)."""
    meta = {x["id"]: x for x in _lista(PLANTILLA)}
    out = []
    for a in lista:
        m = meta.get(a.get("id"), {})
        b = dict(a)
        for k in ("nombre", "fases", "auto"):
            if k not in b and k in m:
                b[k] = m[k]
        out.append(b)
    return out


def cargar(config_dir):
    return fusionar(_lista(pathlib.Path(config_dir) / "aditivos.json"))


def ids_de(it, lista):
    """Aditivos de una tarjeta: los marcados a mano + los automaticos de su fase, sin repetir y en el orden de la lista."""
    marcados = list(it.get("aditivos") or [])
    if not it.get("sin_auto"):
        for a in lista:
            if it.get("fase") in (a.get("auto") or []) and a["id"] not in marcados:
                marcados.append(a["id"])
    return marcados


def lineas(it, lista, omitir=()):
    por_id = {a["id"]: a["texto"] for a in lista}
    return ["- " + por_id[i] for i in ids_de(it, lista) if i in por_id and i not in set(omitir)]
