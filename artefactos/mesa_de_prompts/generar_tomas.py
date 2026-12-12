r"""Mesa de prompts - GENERADOR MANUAL de tomas de video (fase 8).

Lo lanza Claude a mano, una tanda cada vez; no hay proceso vigilando ni boton en la mesa (Anton quito el lanzador automatico el 24 nov 2026).
Genera con Omni (API; 360p, o 720p si la ruta de la tarjeta es api720: paquete de Selvia o caras chicas) las tarjetas V_T## indicadas EN ESE ORDEN, de 2 en 2, pasa el QC (qc.py) y registra cada clip como resultado nuevo
(pendiente de la aprobacion de Anton). Se detiene al llegar al tope diario de peticiones (cuota de Omni 1.2 Tier 1 = 40) o de gasto. Sin reintentos.
Solo genera tarjetas con estado «aprobado» y ruta api360. Una tarjeta ya generada con el mismo prompt (huella) se salta, salvo --rehacer.

Uso (desde trabajo/videos/<Vxx>/):
  python <repo>\herramientas\artefactos\mesa_de_prompts\generar_tomas.py --ids V_T05,V_T06 [--rehacer] [--tope 40] [--tope-usd 15] [--concurrencia 2]
Las claves se leen de .env (Gemini) y de la variable de usuario ELEVENLABS_API_KEY al usarlas; nunca se imprimen.
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import aditivos_meta as AM
import concurrent.futures as cf
import datetime
import hashlib
import json
import math
import os
import pathlib
import re
import subprocess
import sys
import threading
import time
import urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--proyecto", default=".")
ap.add_argument("--servidor", default="http://127.0.0.1:8765")
ap.add_argument("--ids", required=True, help="V_T05,V_T06,...")
ap.add_argument("--rehacer", action="store_true", help="genera aunque la huella ya este lanzada (version nueva)")
ap.add_argument("--tope", type=int, default=100000, help="sin tope por defecto (decision de Anton, 25 nov 2026: solo se informa del gasto en la cabecera de la mesa)")
ap.add_argument("--forzar-res", action="store_true", help="permite --res distinta de la ruta de la tarjeta (por defecto se rechaza: la resolucion la fija la ruta)")
ap.add_argument("--otra-estrategia", action="store_true", help="permite lanzar una tercera tirada de una toma con 2 resultados sin aprobar (antes hay que decidir con Anton un cambio de estrategia)")
ap.add_argument("--tope-usd", type=float, default=1e9)
ap.add_argument("--concurrencia", type=int, default=2)
ap.add_argument("--res", default="auto", choices=["auto", "360p", "720p"], help="auto (por defecto): cada tarjeta usa la resolucion de su ruta (api360 -> 360p, api720 -> 720p; paquete de Selvia o caras chicas = api720, regla de Anton 3 dic 2026). 360p/720p fuerzan una para toda la tanda")
a = ap.parse_args()
PROY = pathlib.Path(a.proyecto).resolve()
DATOS = PROY / "_mesa_local"
REPO = pathlib.Path(__file__).resolve().parents[3]   # el repo creative (el proyecto puede vivir fuera, p. ej. EDITS)
GEM = REPO / ".claude" / "skills" / "drama-ad-machine" / "scripts" / "gemini_run.py"
QC = REPO / ".claude" / "skills" / "drama-ad-machine" / "scripts" / "qc.py"
def res_de(it):
    return a.res if a.res != "auto" else ("720p" if it.get("ruta") == "api720" else "360p")


def usd_s(it):
    return 0.07 * (1.0 if res_de(it) == "720p" else 1931 / 5792)


LOCK = threading.Lock()
FALLOS = {"n": 0}


def leer(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def hoy():
    return datetime.datetime.now().strftime("%Y-%m-%d")


def clave_elevenlabs():
    v = os.environ.get("ELEVENLABS_API_KEY")
    if v:
        return v
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return winreg.QueryValueEx(k, "ELEVENLABS_API_KEY")[0]
    except Exception:
        return None


def item(i):
    d = leer(DATOS / "items" / f"{i}.json")
    d["id"] = i
    return d


def aditivos():
    try:
        return AM.cargar(DATOS / "config")
    except Exception:
        return []


def prompt_final(it, adit):
    # Caja editable de la mesa: si existe, ES el texto que se envia, tal cual (sin consideraciones ni aditivos añadidos).
    if (it.get("prompt_final") or "").strip():
        return it["prompt_final"].strip()
    p = (it.get("prompt_es") or "").strip()
    if (it.get("consideraciones") or "").strip():
        p += "\n\nConsideraciones: " + it["consideraciones"].strip()
    lineas = AM.lineas(it, adit)  # marcados a mano + automaticos de la fase (aditivos_meta.py)
    if lineas:
        p += "\n\n" + "\n".join(lineas)
    return p


def huella(it, adit):
    base = json.dumps([prompt_final(it, adit), it.get("duracion"), it.get("ruta"), [r["path"] for r in it.get("refs", [])]], ensure_ascii=False)
    return hashlib.sha1(base.encode("utf-8")).hexdigest()[:16]


def actualizar(i, patch):
    patch = dict(patch, upd=int(time.time() * 1000))
    try:
        req = urllib.request.Request(f"{a.servidor}/api/doc/items/{i}", data=json.dumps({"op": "update", "data": patch}).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=10).read()
        return
    except Exception:
        pass
    p = DATOS / "items" / f"{i}.json"
    with LOCK:
        d = leer(p)
        d.update(patch)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, p)


def esperado(it):
    lin = []
    for d in it.get("dialogo", []):
        m = re.match(r"^[A-ZÁÉÍÓÚÑ ]+?(?: \(voz en off\))?: (.+)$", d)
        lin.append((m.group(1) if m else d).strip())
    return lin


def usado_hoy():
    n, usd = 0, 0.0
    for p in (DATOS / "items").glob("V_*.json"):
        try:
            for r in leer(p).get("resultados", []):
                if r.get("via") == "api" and r.get("fecha") == hoy():
                    n += 1
                    usd += float(r.get("coste_usd") or 0)
        except Exception:
            pass
    return n, usd


def generar(it, adit):
    if (DATOS.parent / "STOP").exists():
        print(f"[{it.get('titulo')}] no se lanza: hay un fichero _mesa_local/STOP (Anton pidio parar)", flush=True)
        return
    i = it["id"]
    tid = i[2:]
    hu = huella(it, adit)
    v = max([r.get("v", 0) for r in it.get("resultados", [])] + [0]) + 1
    dur = int(max(3, min(15, math.ceil(float(it.get("duracion") or 4)))))
    out = f"TAKES/{tid}_v{v}.mp4"
    (PROY / "TAKES" / "_jobs").mkdir(parents=True, exist_ok=True)
    refs = []
    for r in it.get("refs", []):
        p = r["path"]
        # las rutas son del proyecto o de _mesa_local/media (p. ej. res/...)
        if not (PROY / p).exists() and (DATOS / "media" / p).exists():
            p = f"_mesa_local/media/{p}"
        refs.append(p)
    faltan = [r for r in refs if not (PROY / r).exists()]
    if faltan:
        actualizar(i, {"gen_estado": "error", "gen_error": "Faltan referencias: " + ", ".join(faltan), "lanzado": hu})
        print(f"[{tid}] faltan refs", flush=True)
        return
    job = {"jobs": [{"key": f"{tid}_v{v}", "kind": "video", "out": out, "prompt": prompt_final(it, adit), "refs": refs,
                     "aspect_ratio": "9:16", "resolution": res_de(it), "duration": dur}]}
    jf = PROY / "TAKES" / "_jobs" / f"{tid}_v{v}.json"
    jf.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
    actualizar(i, {"gen_estado": "generando", "gen_error": "", "lanzado": hu, "gen_desde": int(time.time())})
    print(f"[{tid}] generando v{v} ({dur} s)", flush=True)
    env = dict(os.environ)
    k = clave_elevenlabs()
    if k:
        env["ELEVENLABS_API_KEY"] = k
    r = subprocess.run([sys.executable, str(GEM), "--jobs", str(jf), "--env", str(REPO / ".env"), "--concurrency", "1"],
                       cwd=str(PROY), env=env, capture_output=True, text=True, timeout=1500)
    salida = (r.stdout or "") + (r.stderr or "")
    if not (PROY / out).exists():
        if "may have been billed" in salida.lower():
            with LOCK:
                FALLOS["n"] += 1
        err = " | ".join(l for l in salida.strip().splitlines() if l.startswith(("FAIL", "ERROR", "BLOCK")) or "fail" in l.lower())[-700:] or salida.strip()[-700:]
        actualizar(i, {"gen_estado": "error", "gen_error": "No se generó la toma. " + err, "lanzado": hu})
        print(f"[{tid}] ERROR: {err[:200]}", flush=True)
        return
    nota = ""
    esp = PROY / "TAKES" / f"{tid}.expect.txt"
    lin = esperado(it)
    if lin:
        esp.write_text("\n".join(lin) + "\n", encoding="utf-8")
    try:
        cmd = [sys.executable, str(QC), str(PROY / out), "--frames", "5"] + (["--expect-file", str(esp)] if lin else [])
        q = subprocess.run(cmd, cwd=str(PROY), env=env, capture_output=True, text=True, timeout=600)
        flags = [l[5:].strip() for l in (q.stdout or "").splitlines() if l.startswith("FLAG")]
        nota = "QC automático: " + ("sin banderas." if not flags else "BANDERAS: " + " | ".join(flags)) + " Falta tu juicio de acting, mirada y voz."
    except Exception as e:
        nota = f"QC automático no disponible ({e}). Falta tu juicio."
    res = {"path": out, "v": v, "origen": "prompt", "estado": "pendiente", "nota": nota, "prompt": prompt_final(it, adit),
           "via": "api", "res": res_de(it), "coste_usd": round(dur * usd_s(it), 2), "fecha": hoy()}
    actual = leer(DATOS / "items" / f"{i}.json")
    actualizar(i, {"resultados": actual.get("resultados", []) + [res], "gen_estado": "ok", "gen_error": "", "lanzado": hu})
    print(f"[{tid}] OK v{v} {nota[:120]}", flush=True)


def main():
    ids = [x.strip() for x in a.ids.split(",") if x.strip()]
    adit = aditivos()
    n, usd = usado_hoy()
    cola = []
    for i in ids:
        it = item(i)
        if it.get("motor_manual"):
            print(f"[{i}] se salta ({it['motor_manual']} a mano: lo genera el director)", flush=True)
            continue
        if it.get("estado") != "aprobado" or it.get("ruta", "api360") not in ("api360", "api720"):
            print(f"[{i}] se salta (no aprobada o su ruta no es API)", flush=True)
            continue
        if a.res != "auto" and not a.forzar_res and a.res != ("720p" if it.get("ruta") == "api720" else "360p"):
            print(f"[{i}] se salta (--res {a.res} no coincide con la ruta {it.get('ruta', 'api360')} de la tarjeta; la fija la ruta. Usa --forzar-res solo si Anton lo pide)", flush=True)
            continue
        malos = [r for r in it.get("resultados", []) if r.get("estado") not in ("aprobado", None, "") or r.get("nota")]
        sin_aprobar = [r for r in it.get("resultados", []) if r.get("estado") != "aprobado"]
        if len(sin_aprobar) >= 2 and not any(r.get("estado") == "aprobado" for r in it.get("resultados", [])) and not a.otra_estrategia:
            print(f"[{i}] PARA: lleva {len(sin_aprobar)} tiradas sin aprobar. No lances la tercera igual: cambia de estrategia con Anton (otro frame, otro motor, a mano) y usa --otra-estrategia", flush=True)
            continue
        if not a.rehacer and it.get("lanzado") == huella(it, adit) and it.get("gen_estado") in ("ok", "error"):
            print(f"[{i}] se salta (ya lanzada con este prompt)", flush=True)
            continue
        dur = int(max(3, min(15, math.ceil(float(it.get("duracion") or 4)))))
        if n >= a.tope or usd + dur * usd_s(it) > a.tope_usd:
            print(f"Tope alcanzado ({n}/{a.tope} peticiones, ${usd:.2f}/${a.tope_usd}): quedan sin lanzar {i} y las siguientes.", flush=True)
            break
        cola.append(it)
        n += 1
        usd += dur * usd_s(it)
    print(f"En cola: {len(cola)} tomas, gasto estimado hoy tras la tanda ${usd:.2f}", flush=True)
    with cf.ThreadPoolExecutor(max_workers=a.concurrencia) as ex:
        list(ex.map(lambda it: generar(it, adit), cola))
    print("Tanda terminada.", flush=True)


if __name__ == "__main__":
    main()
