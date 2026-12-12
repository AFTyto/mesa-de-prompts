r"""Mesa de prompts - REGISTRO DE USO (para ver que sobra y que falta de la mesa). Escribe una linea JSON por evento en <proyecto>/_mesa_local/uso/uso.jsonl.

Lo alimentan tres fuentes, sin que nadie tenga que hacer nada:
  - la pagina (clics, cambios, cambios de fase, errores, controles que se ofrecen, notas de uso) via /api/uso;
  - el servidor (cada guardado de tarjeta: que campos cambian y cuanto texto, nunca el texto; errores);
  - los scripts de Claude (cada ejecucion: nombre y argumentos).
No guarda prompts, notas ni contenido de tarjetas: solo nombres de campos, longitudes y etiquetas de botones. Nada sale del PC y nada se commitea (esta dentro de _mesa_local).

Uso desde un script (ya lo llevan los principales; busca el proyecto subiendo desde la carpeta actual):
    import uso_log; uso_log.script(__file__)
Uso por terminal (Claude o Anton, para dejar una nota de lo que sobra, falta o no funciona):
    python <repo>\herramientas\artefactos\mesa_de_prompts\uso_log.py nota "texto" --tipo falta|sobra|bug|idea|bien [--toma T21]
El informe: uso_informe.py."""
import argparse
import json
import pathlib
import sys
import threading
import time

_LOCK = threading.Lock()


def proyecto_de(desde=None):
    p = pathlib.Path(desde or ".").resolve()
    for q in [p] + list(p.parents):
        if (q / "_mesa_local").is_dir():
            return q
    return None


def log(evento, proyecto=None, **datos):
    """Anade un evento. No falla nunca (un registro roto no debe romper la mesa)."""
    try:
        proy = pathlib.Path(proyecto) if proyecto else proyecto_de()
        if not proy:
            return False
        d = proy / "_mesa_local" / "uso"
        d.mkdir(parents=True, exist_ok=True)
        reg = {"ts": int(time.time() * 1000), "e": evento}
        reg.update({k: v for k, v in datos.items() if v is not None})
        with _LOCK, open(d / "uso.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(reg, ensure_ascii=False) + "\n")
        return True
    except Exception:
        return False


def script(nombre):
    """Registra la ejecucion de un script de la mesa (nombre y argumentos)."""
    log("script", origen="claude", s=pathlib.Path(nombre).stem, args=" ".join(sys.argv[1:])[:160])


def main():
    ap = argparse.ArgumentParser(description="Deja una nota de uso (que sobra, que falta, que falla)")
    ap.add_argument("accion", choices=["nota"])
    ap.add_argument("texto")
    ap.add_argument("--tipo", default="idea", choices=["falta", "sobra", "bug", "idea", "bien"])
    ap.add_argument("--toma", default="")
    ap.add_argument("--proyecto", default=None)
    a = ap.parse_args()
    ok = log("nota", proyecto=a.proyecto, origen="claude", tipo=a.tipo, txt=a.texto, toma=a.toma or None)
    print("Nota registrada." if ok else "No encuentro un proyecto con _mesa_local (ejecuta desde la carpeta del proyecto o pasa --proyecto).")


if __name__ == "__main__":
    main()
