r"""Mesa de prompts - las IMAGENES aprobadas (selfies, hojas de personaje, escenarios, paquete) pasan solas a su carpeta.

Cuando un resultado de imagen queda APROBADO en la mesa, se copia a la carpeta del proyecto con el nombre de siempre (el de V565):
  fase retratos   (tarjeta ret_<n>)   -> CAST/<n>_front.png   (el aprobado vigente)  +  CAST/<n>_retrato_v<N>.png   (esa version, queda de archivo)
  fase hojas      (tarjeta <n>)       -> CAST/<n>_sheet.png   (el aprobado vigente)  +  CAST/<n>_sheet_v<N>.png     (esa version, queda de archivo)
  fase escenarios (tarjeta esc_<x>)   -> ENV/<x>.png          +  ENV/<x>_v<N>.png
  fase producto   (tarjeta <p>)       -> ENV/<p>.png          +  ENV/<p>_v<N>.png
  fase swapA      (tarjeta A_T##)     -> TOMAS/APROBADAS/T##.png  +  TOMAS/APROBADAS/T##_swap_v<N>.png   (el frame inicial aprobado de la toma)
<n> es el campo "archivo" de la tarjeta si lo tiene (p. ej. patricia_hinchada) y si no, el id sin el prefijo. Nada se borra: si cambia el
aprobado vigente, el anterior pasa a <carpeta>/_retirados/.
El servidor de la mesa lo llama al guardar una tarjeta con resultados; a mano, desde trabajo/videos/<Vxx>/:
  python <repo>\herramientas\artefactos\mesa_de_prompts\aprobados_imagenes.py --todo      (revisa todas las tarjetas de esas fases)
  python <repo>\herramientas\artefactos\mesa_de_prompts\aprobados_imagenes.py ret_patricia (una)
"""
import filecmp
import json
import pathlib
import shutil
import sys
import threading
import time

LOCK = threading.Lock()
FASES = {
    "retratos": ("CAST", "ret_", "_front", "_retrato_v"),
    "hojas": ("CAST", "", "_sheet", "_sheet_v"),
    "escenarios": ("ENV", "esc_", "", "_v"),
    "producto": ("ENV", "", "", "_v"),
    "swapA": ("TOMAS/APROBADAS", "A_", "", "_swap_v"),   # el frame inicial aprobado de cada toma: T##.png
    "paqplanos": ("TOMAS/APROBADAS", "P_", "", "_paq_v"),  # el frame con el paquete de Selvia reemplaza al T##.png del swap (el viejo va a _retirados/)
    "limpios": ("TOMAS/APROBADAS", "L_", "", "_limpio_v"),  # solo si la tarjeta lleva "final": true (limpiar era el unico paso)
}


def _origen(proy, ruta):
    for base in (proy, proy / "_mesa_local" / "media"):
        p = base / ruta
        if p.is_file():
            return p
    return None


def _poner(origen, destino):
    """Copia origen -> destino sin perder nada: si destino existe y es distinto, el viejo va a _retirados/. Devuelve True si copio."""
    if destino.exists():
        if filecmp.cmp(origen, destino, shallow=False):
            return False
        retirados = destino.parent / "_retirados"
        retirados.mkdir(exist_ok=True)
        shutil.move(str(destino), str(retirados / f"{destino.stem}_{time.strftime('%Y%m%d_%H%M%S')}{destino.suffix}"))
    shutil.copy2(origen, destino)
    return True


def sincronizar(proy, item_id):
    proy = pathlib.Path(proy)
    f = proy / "_mesa_local" / "items" / f"{item_id}.json"
    if not f.is_file():
        return "no existe"
    d = json.loads(f.read_text(encoding="utf-8"))
    cfg = FASES.get(d.get("fase"))
    if not cfg:
        return "fase sin carpeta"
    carpeta, prefijo, sufijo, ver = cfg
    if d.get("fase") == "limpios" and not d.get("final"):
        return "paso intermedio (no es final)"
    nombre = d.get("archivo") or (item_id[len(prefijo):] if prefijo and item_id.startswith(prefijo) else item_id)
    aprobados = [r for r in d.get("resultados", []) if r.get("estado") == "aprobado" and r.get("path")]
    if not aprobados:
        return "sin aprobado"
    with LOCK:
        dest = proy / carpeta
        dest.mkdir(parents=True, exist_ok=True)
        hechos = []
        for r in aprobados:
            o = _origen(proy, r["path"])
            if o is None:
                hechos.append(f"v{r.get('v')}: falta {r['path']}")
                continue
            ext = o.suffix.lower() or ".png"
            # En TOMAS/APROBADAS solo vive el T##.png vigente: las versiones van a TOMAS/_versiones (no se mezclan con lo aprobado)
            arch = proy / "TOMAS" / "_versiones" if carpeta == "TOMAS/APROBADAS" else dest
            arch.mkdir(parents=True, exist_ok=True)
            _poner(o, arch / f"{nombre}{ver}{r.get('v')}{ext}")
        vigente = max(aprobados, key=lambda r: r.get("v", 0))
        o = _origen(proy, vigente["path"])
        if o is not None:
            ext = o.suffix.lower() or ".png"
            copiado = _poner(o, dest / f"{nombre}{sufijo}{ext}")
            hechos.append(f"{carpeta}/{nombre}{sufijo}{ext} <- v{vigente.get('v')}" + (" (nuevo)" if copiado else " (al dia)"))
        return "; ".join(hechos)


def sincronizar_en_hilo(proy, item_id):
    def _t():
        try:
            print("[aprobados_imagenes]", item_id, sincronizar(proy, item_id), flush=True)
        except Exception as e:
            print("[aprobados_imagenes] error", item_id, e, flush=True)
    threading.Thread(target=_t, daemon=True).start()


if __name__ == "__main__":
    proy = pathlib.Path(".").resolve()
    if "--todo" in sys.argv:
        for q in sorted((proy / "_mesa_local" / "items").glob("*.json")):
            try:
                fase = json.loads(q.read_text(encoding="utf-8")).get("fase")
            except Exception:
                continue
            if fase in FASES:
                print(q.stem, "->", sincronizar(proy, q.stem), flush=True)
    else:
        for i in [a for a in sys.argv[1:] if not a.startswith("-")]:
            print(i, "->", sincronizar(proy, i), flush=True)
