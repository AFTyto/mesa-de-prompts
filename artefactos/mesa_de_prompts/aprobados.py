r"""Mesa de prompts - carpeta de tomas APROBADAS en 1080 con el nombre de la secuencia. 

Cuando un clip queda APROBADO en la mesa (o Anton sube uno hecho en Flow, que entra ya aprobado), se copia solo a
<proyecto>/APROBADOS_1080/<Vxx>_T##.mov  (p. ej. V565_T01.mov; la union T44+T45 queda como V565_T44.mov), para seguir la secuencia del montaje.
  - clip de API a 360p: se escala a 1080 y se copia el 1080;
    se escala con el ESCALADOR PORTABLE (escalador_portable/escalar.py: receta de upscale basic 65 % Nomos + 35 % lanczos + grano, ONNX, vale en AMD/NVIDIA/CPU, sin ComfyUI).
  - clip de Flow a 720p (o de cualquier resolucion < 1080 de ancho): se escala a 1080 igual que los de API (comprobado de punta a punta el 1 dic 2026);
  - clip que ya es >= 1080 (Flow 1080p, paquetes): no se reescala.
  - FORMATO DE ENTREGA (decidido por Anton el 30 nov 2026, automatico): ProRes .mov, todo fotograma clave (decodifica rapido en Premiere), audio PCM 48 kHz, 10 bits 4:2:2,
    con el perfil elegido por la duracion para que el peso no se dispare (~22 MB/s HQ, ~15 MB/s 422, ~10 MB/s LT a 1080x1920 y 24 fps; un clip pesa como maximo ~180 MB):
      hasta 8 s -> ProRes 422 HQ · hasta 12 s -> ProRes 422 · mas de 12 s -> ProRes 422 LT.
    TAKES_1080/ conserva el escalado en mp4 (intermedio); lo que se monta es APROBADOS_1080/*.mov. Los .mp4 antiguos ya recodificados se respetan mientras esten al dia.
  - si Anton cambia la version aprobada, la carpeta se actualiza; si deja de haber clip aprobado, el archivo viejo pasa a APROBADOS_1080/_retirados/ (no se borra nada).
Lo llama el servidor de la mesa tras guardar una tarjeta V_T## (SOLO si el interruptor «Escalado auto» de la barra esta encendido;
ver `escalado_automatico` en servidor_local.py) y se puede lanzar a mano (desde trabajo/videos/<Vxx>/):
  python <repo>\herramientas\artefactos\mesa_de_prompts\aprobados.py --todo        (todas las tarjetas, UNA DETRAS DE OTRA)
  python <repo>\herramientas\artefactos\mesa_de_prompts\aprobados.py V_T05          (una)
Con el escalado automatico apagado, lo lanza el boton «Escalar todos» de la mesa (misma funcion `escalar_todos`).
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

LOCK = threading.Lock()


def _leer(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def _ancho(p):
    return int(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width", "-of", "csv=p=0", str(p)]).decode().strip())


def _duracion(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).decode().strip())


def _perfil_prores(dur):
    """Gestion de peso automatica: perfil segun la duracion (a 1080x1920, 24 fps el HQ ronda 22 MB/s, el 422 15 MB/s y el LT 10 MB/s; tope ~180 MB por clip)."""
    if dur <= 8:
        return 3, "422 HQ"
    if dur <= 12:
        return 2, "422"
    return 1, "422 LT"


def _a_prores(fuente, destino):
    """fuente (mp4 escalado o clip >= 1080) -> destino .mov ProRes con el perfil segun su duracion. Devuelve (ok, texto)."""
    dur = _duracion(fuente)
    perfil, nombre_perfil = _perfil_prores(dur)
    tmp = destino.with_name(destino.stem + ".tmp.mov")
    # clips que no son 9:16 exacto (p. ej. Seedance 480x854 -> 1080x1922): se recortan 1-2 px para entregar 1080x1920
    try:
        al = int(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=height", "-of", "csv=p=0", str(fuente)]).decode().strip())
    except Exception:
        al = 1920
    recorte = ["-vf", "crop=1080:1920"] if 1920 < al <= 1930 else []
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(fuente), "-map", "0:v:0", "-map", "0:a?"] + recorte + ["-c:v", "prores_ks", "-profile:v", str(perfil), "-vendor", "apl0",
           "-pix_fmt", "yuv422p10le", "-fps_mode", "passthrough", "-c:a", "pcm_s16le", "-ar", "48000", str(tmp)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if r.returncode != 0 or not tmp.exists() or abs(_duracion(tmp) - dur) > 1 / 12:
        tmp.unlink(missing_ok=True)
        return False, "ffmpeg: " + (r.stderr or "")[-200:]
    os.replace(tmp, destino)
    return True, f"ProRes {nombre_perfil}, {destino.stat().st_size / 1e6:.0f} MB"


def _guardar(proy, item_id, patch, servidor):
    """Escribe en la tarjeta por el propio servidor (se serializa con lo que Anton guarda en la pagina); si no responde, a disco."""
    patch = dict(patch, upd=int(time.time() * 1000), _sin_sync=True)
    try:
        # si Anton cambio de proyecto en la cabecera, el servidor ya atiende OTRO: escribir por el serviria la tarjeta en el proyecto equivocado; en ese caso se escribe a disco
        activo = json.loads(urllib.request.urlopen(servidor + "/api/proyectos", timeout=5).read().decode("utf-8")).get("activo")
        if activo != proy.name:
            raise RuntimeError("el servidor atiende otro proyecto")
        req =urllib.request.Request(f"{servidor}/api/doc/items/{item_id}", data=json.dumps({"op": "update", "data": patch}).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=10).read()
        return
    except Exception:
        pass
    p = proy / "_mesa_local" / "items" / f"{item_id}.json"
    d = _leer(p)
    patch.pop("_sin_sync", None)
    d.update(patch)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def sincronizar(proy, item_id, servidor="http://127.0.0.1:8765"):
    """Envoltorio: marca la tarjeta con «escalando» (campo `escalando` = {desde, paso}) mientras escala o convierte, para que la pagina lo avise, y lo quita siempre al acabar."""
    proy = pathlib.Path(proy).resolve()
    marcado = [False]

    def marca(paso):
        marcado[0] = True
        _guardar(proy, item_id, {"escalando": {"desde": time.time(), "paso": paso}}, servidor)

    try:
        return _sincronizar(proy, item_id, servidor, marca)
    finally:
        if marcado[0]:
            _guardar(proy, item_id, {"escalando": None}, servidor)


def _sincronizar(proy, item_id, servidor, marca):
    if not re.fullmatch(r"V_T\d+(?:_H\d+|_VO)?", item_id):
        return "no es una toma de video"
    p = proy / "_mesa_local" / "items" / f"{item_id}.json"
    d = _leer(p)
    titulo = d.get("titulo", item_id)
    m = re.search(r"T(\d+)(?:[-_ ]?ext[-_ ]?(\d+))?", titulo, re.I)
    n = int(m.group(1)) if m else int(item_id[3:])
    # tomas extra (elipsis, contraplanos): «T08-ext1» -> V565_T08-ext1.mp4; `titulo_alias` = otros nombres del MISMO clip (se copia con cada uno)
    nombre = f"{proy.name}_T{n:02d}-ext{m.group(2)}.mp4" if m and m.group(2) else f"{proy.name}_T{n:02d}.mp4"
    mh = re.fullmatch(r"V_T\d+_H(\d+)", item_id)   # variante de hook de la misma toma: V623_T01-H3.mp4 (la base «hooks 1 y 2» sigue siendo V623_T01.mp4)
    if mh:
        nombre = f"{proy.name}_T{n:02d}-H{mh.group(1)}.mp4"
    if re.fullmatch(r"V_T\d+_VO", item_id):   # VO del personaje a camara que va DETRAS de la toma n: V565_T27_VO.mp4 (se usa solo su audio en edicion)
        nombre = f"{proy.name}_T{n:02d}_VO.mp4"
    out = proy / "APROBADOS_1080"
    dst = out / nombre
    alias = []
    for al in d.get("titulo_alias", []):
        ma = re.search(r"T(\d+)(?:[-_ ]?ext[-_ ]?(\d+))?", al, re.I)
        if ma:
            alias.append(f"{proy.name}_T{int(ma.group(1)):02d}-ext{ma.group(2)}.mp4" if ma.group(2) else f"{proy.name}_T{int(ma.group(1)):02d}.mp4")
    nombre = nombre[:-4] + ".mov"             # entrega en ProRes .mov (ver docstring); los .mp4 antiguos se tratan como «legado»
    alias = [a[:-4] + ".mov" for a in alias]
    dst = out / nombre
    legado = out / (nombre[:-4] + ".mp4")
    rs = d.get("resultados", [])
    ok = [r for r in rs if r.get("estado") == "aprobado" and str(r.get("path", "")).lower().endswith((".mp4", ".mov", ".webm"))]
    with LOCK:
        if not ok:
            viejos = [x for x in (dst, legado) if x.exists()]
            if viejos:
                (out / "_retirados").mkdir(parents=True, exist_ok=True)
                for x in viejos:
                    shutil.move(str(x), str(out / "_retirados" / f"{x.stem}_{int(time.time())}{x.suffix}"))
                _guardar(proy, item_id, {"final": "", "aprobados_aviso": ""}, servidor)
                return f"{nombre}: ya no hay clip aprobado, el archivo pasó a _retirados"
            return "sin clip aprobado"
        r = max(ok, key=lambda x: x.get("v", 0))
        src = proy / r["path"]
        if not src.exists():
            _guardar(proy, item_id, {"aprobados_aviso": f"Falta el archivo del clip aprobado: {r['path']}"}, servidor)
            return "falta el clip"
        fuente = None
        esc = r.get("escalado")
        if esc and (proy / esc).exists():
            fuente = proy / esc
        elif _ancho(src) >= 1080 or (proy / "_mesa_local" / "config" / "sin_escalar.flag").exists():
            # proyecto «sin escalar» (V786: se trabaja y se entrega a 720p): el clip pasa tal cual, sin Nomos
            fuente = src
        else:
            marca("Escalando a 1080 (Nomos; tarda unos minutos)")
            (proy / "TAKES_1080").mkdir(exist_ok=True)
            repo = pathlib.Path(__file__).resolve().parents[3]
            cmd = [sys.executable, str(repo / "herramientas" / "escalado" / "escalador_portable" / "escalar.py"), str(src), "-o", str(proy / "TAKES_1080" / src.name)]
            run = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
            cand = proy / "TAKES_1080" / src.name
            if cand.exists():
                fuente = cand
                r["escalado"] = f"TAKES_1080/{src.name}"
            else:
                _guardar(proy, item_id, {"aprobados_aviso": "Falló el escalado a 1080: " + ((run.stdout or "") + (run.stderr or ""))[-200:]}, servidor)
                return "falló el escalado"
        out.mkdir(exist_ok=True)
        al_dia = lambda x: x.exists() and x.stat().st_mtime >= fuente.stat().st_mtime
        detalle = ""
        if al_dia(dst):
            pass
        elif al_dia(legado):   # .mp4 antiguo ya recodificado y al dia: se respeta
            dst = legado
            nombre = legado.name
        else:
            for x in (dst, legado):
                if x.exists():
                    (out / "_retirados").mkdir(parents=True, exist_ok=True)
                    shutil.move(str(x), str(out / "_retirados" / f"{x.stem}_{int(time.time())}{x.suffix}"))
            marca("Convirtiendo a ProRes .mov")
            ok_p, detalle = _a_prores(fuente, dst)
            if not ok_p:
                _guardar(proy, item_id, {"aprobados_aviso": "Falló la conversión a ProRes: " + detalle}, servidor)
                return "falló la conversión a ProRes"
        for al in alias:   # mismo clip con el otro nombre de la secuencia
            if dst.suffix == ".mov" and (not (out / al).exists() or (out / al).stat().st_size != dst.stat().st_size):
                shutil.copy2(dst, out / al)
        r["final"] = f"APROBADOS_1080/{nombre}"
        nuevos = [r if x.get("v") == r.get("v") else x for x in rs]
        _guardar(proy, item_id, {"resultados": nuevos, "final": r["final"], "aprobados_aviso": ""}, servidor)
        return f"{nombre} <- v{r.get('v')} ({fuente.name})" + (f" · {detalle}" if detalle else "")


def sincronizar_en_hilo(proy, item_id):
    def _t():
        try:
            print("[aprobados]", item_id, sincronizar(proy, item_id), flush=True)
        except Exception as e:
            print("[aprobados] error", item_id, e, flush=True)
    threading.Thread(target=_t, daemon=True).start()


def _huellas(*dirs):
    """Marcas de tiempo de lo que se escribe (APROBADOS_1080 y TAKES_1080). Si cambia entre dos llamadas, HA HABIDO trabajo."""
    out = {}
    for d in dirs:
        try:
            for f in pathlib.Path(d).iterdir():
                if f.suffix.lower() in (".mov", ".mp4"):
                    out[str(f).lower()] = f.stat().st_mtime_ns
        except OSError:
            pass
    return out


def escalar_todos(proy, servidor="http://127.0.0.1:8765", avisa=None):
    """ESCALADO EN SECUENCIA: una toma DETRAS DE OTRA, nunca dos a la vez.

    Es lo que hace el boton «Escalar todos» de la mesa cuando el interruptor «Escalado auto» esta APAGADO
    (p. ej. porque Claude esta ocupando la VRAM: si se escalaran a la vez que el modelo, pelearian por la GPU),
    y lo mismo que `aprobados.py --todo`. Repasa las tarjetas V_T## en el orden de la secuencia; lo que ya esta
    al dia se comprueba y se salta (no se re-escala ni se re-codifica nada).
    `avisa(dict)` recibe {total, i, toma, estado, msg} de cada paso, para que la pagina lo cuente en vivo.
    Devuelve {"tomas", "escalados", "al_dia", "sin_clip", "retirados", "errores"}.
    Nota: el conteo de "escalado" vs "al dia" se hace comparando los archivos de salida; si a la vez esta
    corriendo un escalado suelto (automatico encendido) el conteo puede desviarse en alguna toma."""
    proy = pathlib.Path(proy).resolve()
    tarjetas = sorted((proy / "_mesa_local" / "items").glob("V_T*.json"),
                      key=lambda x: [int(t) for t in re.findall(r"\d+", x.stem)])
    if avisa:
        try:
            avisa({"total": len(tarjetas), "i": 0, "estado": "empezando"})   # el total, desde el primer momento
        except Exception:
            pass
    dirs = (proy / "APROBADOS_1080", proy / "TAKES_1080")
    res = {"tomas": len(tarjetas), "escalados": [], "al_dia": 0, "sin_clip": 0, "retirados": 0, "errores": []}
    for i, f in enumerate(tarjetas, 1):
        if avisa:
            try:
                avisa({"total": len(tarjetas), "i": i, "toma": f.stem, "estado": "repasando"})
            except Exception:
                pass
        antes = _huellas(*dirs)
        try:
            msg = sincronizar(proy, f.stem, servidor)
        except Exception as e:
            msg = "error: %s" % e
        m = str(msg)
        trabajo = _huellas(*dirs) != antes
        if "sin clip" in m:
            estado = "sin clip"
            res["sin_clip"] += 1
        elif "_retirados" in m:
            estado = "retirado"
            res["retirados"] += 1
        elif m.startswith(("fall", "error", "falta el")):
            estado = "error"
            res["errores"].append(f.stem)
        elif trabajo:
            estado = "escalado"
            res["escalados"].append(f.stem)
        else:
            estado = "al dia"
            res["al_dia"] += 1
        if avisa:
            try:
                avisa({"total": len(tarjetas), "i": i, "toma": f.stem, "estado": estado, "msg": m[:200]})
            except Exception:
                pass
    return res


if __name__ == "__main__":
    proy = pathlib.Path(".").resolve()
    if "--todo" in sys.argv:
        escalar_todos(proy, avisa=lambda d: print(d["toma"], "->", d["msg"], flush=True))
    else:
        for i in sys.argv[1:]:
            print(i, "->", sincronizar(proy, i))
