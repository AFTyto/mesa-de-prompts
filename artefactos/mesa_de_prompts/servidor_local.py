r"""Mesa de prompts LOCAL (sin la nube de claude.ai: sin limite de tamano, sirve imagenes y VIDEOS en HD).

Uso (desde trabajo/videos/<Vxx>/, que es la carpeta del proyecto):
    python <repo>\herramientas\artefactos\mesa_de_prompts\servidor_local.py [--puerto 8765] [--no-abrir]
Abre http://127.0.0.1:8765 en el navegador.

Datos:  <proyecto>/_mesa_local/items/<id>.json   (una pieza por fichero, los mismos campos que la mesa antigua)
        <proyecto>/_mesa_local/config/{aditivos,fases,personajes}.json   ({"lista": [...]})
        <proyecto>/_mesa_local/escalada_estado.json   (va contando el «Escalar todos» en curso)
        ~/.mesa_prompts/escalado.json   ({"automatico": true|false}) interruptor DEL PC para el escalado a 1080:
                apagado = al aprobar no se escala nada; se lanza con el boton «Escalar todos» de la barra, en secuencia.
Medios: cualquier ruta relativa de una pieza (ref/..., res/..., TOMAS/B/T48_B_v1.png, VIDEOS/x.mp4) se sirve de
        <proyecto>/_mesa_local/media/<ruta> y, si no esta, de <proyecto>/<ruta>. Con soporte de Range (videos).
Claude (u otro script) puede editar los .json directamente: la pagina se refresca sola en 2-3 s.
Solo escucha en 127.0.0.1.
"""
import argparse
import aditivos_meta as AM
import json
import mimetypes
import os
import re
import sys
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

AQUI = Path(__file__).resolve().parent
LOCK = threading.Lock()


def leer(p):
    d = json.loads(Path(p).read_text(encoding="utf-8"))
    return d.get("data", d) if isinstance(d, dict) and set(d) <= {"data", "version", "id"} and "data" in d else d


def escribir(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(p.parent), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


# ---------------------------------------------------------------- escalado ------------------------------------------------------------------
# El escalado a 1080 (aprobados.py) usa la GPU. Es un interruptor DEL PC, no del proyecto: si esta apagado, al
# aprobar un clip no se escala nada (el clip se queda aprobado y sin pasar a APROBADOS_1080) y es el boton
# «Escalar todos» de la barra quien los procesa en secuencia, uno detras de otro. Se usa apagado cuando
# Claude esta ocupando la VRAM. Estado: ~/.mesa_prompts/escalado.json (fuera del repo; no hay claves).
PREFS_ESCALADO = Path.home() / ".mesa_prompts" / "escalado.json"
ESCALADA = {"running": False}          # una sola escalada a la vez en este servidor


def escalado_automatico():
    try:
        return bool(leer(PREFS_ESCALADO).get("automatico", True))
    except Exception:
        return True          # sin fichero: el comportamiento de siempre (escalar al aprobar)


def cambiar_escalado_automatico(v):
    PREFS_ESCALADO.parent.mkdir(parents=True, exist_ok=True)
    escribir(PREFS_ESCALADO, {"automatico": bool(v), "cambiado": int(__import__("time").time())})
    return escalado_automatico()


def pendiente_video(d):
    """Tarjeta de video con un clip aprobado que TODAVIA no se ha pasado a APROBADOS_1080 (cuenta barata: solo el json)."""
    if not re.fullmatch(r"V_T\d+(?:_H\d+|_VO)?", str(d.get("id", ""))):
        return False
    for r in d.get("resultados") or []:
        if isinstance(r, dict) and r.get("estado") == "aprobado" and str(r.get("path", "")).lower().endswith((".mp4", ".mov", ".webm")) and not r.get("final"):
            return True
    return False


def estado_escalada(datos):
    """Lo que va contando la escalada en curso (_mesa_local/escalada_estado.json). No entra en el sello: cambia cada pocos segundos."""
    p = Path(datos) / "escalada_estado.json"
    if not p.exists():
        return None
    try:
        d = leer(p)
    except Exception:
        return None
    d["running"] = ESCALADA["running"]
    return d


def lanzar_escalada(mesa, puerto):
    """Escala EN SECUENCIA todas las tomas con clip aprobado (las al dia se saltan). Devuelve False si ya hay una en curso."""
    if ESCALADA["running"]:
        return False
    ESCALADA["running"] = True
    archivo = mesa.datos / "escalada_estado.json"
    servidor = "http://127.0.0.1:%d" % puerto

    def avisa(d):
        try:
            escribir(archivo, dict(d, ts=int(__import__("time").time())))
        except Exception:
            pass

    def _t():
        try:
            sys.path.insert(0, str(AQUI))
            from aprobados import escalar_todos
            r = escalar_todos(mesa.proyecto, servidor, avisa)   # el primer aviso (con el total) lo da la propia funcion
            avisa({"i": r["tomas"], "total": r["tomas"], "estado": "terminado",
                   "escalados": len(r["escalados"]), "al_dia": r["al_dia"], "sin_clip": r["sin_clip"],
                   "errores": r["errores"]})
            print("[escalada]", r["tomas"], "tomas ·", len(r["escalados"]), "escaladas ·", r["al_dia"], "al dia",
                  ("· errores " + ",".join(r["errores"])) if r["errores"] else "", flush=True)
            try:
                import uso_log
                uso_log.log("escalada", proyecto=mesa.proyecto, origen="servidor",
                            tomas=r["tomas"], escalados=len(r["escalados"]), al_dia=r["al_dia"], errores=len(r["errores"]))
            except Exception:
                pass
        except Exception as e:
            avisa({"i": 0, "total": 0, "estado": "error", "msg": str(e)[:200]})
            print("[escalada] error", e, flush=True)
        finally:
            ESCALADA["running"] = False
    threading.Thread(target=_t, daemon=True).start()
    return True


class Mesa:
    def __init__(self, proyecto):
        self.proyecto = Path(proyecto).resolve()
        self.datos = self.proyecto / "_mesa_local"
        self.media = self.datos / "media"
        (self.datos / "items").mkdir(parents=True, exist_ok=True)
        (self.datos / "config").mkdir(parents=True, exist_ok=True)

    def estado(self):
        items, stamp = [], 0
        for p in sorted((self.datos / "items").glob("*.json")):
            try:
                d = leer(p)
            except Exception:
                continue
            d["id"] = p.stem
            items.append(d)
            stamp = max(stamp, p.stat().st_mtime_ns)
        cfg = {}
        for n in ("aditivos", "fases", "personajes"):
            p = self.datos / "config" / f"{n}.json"
            cfg[n] = []
            if p.exists():
                try:
                    cfg[n] = leer(p).get("lista", [])
                    if n == "aditivos":
                        cfg[n] = AM.fusionar(cfg[n])
                except Exception:
                    pass
                stamp = max(stamp, p.stat().st_mtime_ns)
        pl = self.datos / "config" / "lanzador.json"
        cfg["lanzador"] = {}
        if pl.exists():
            try:
                cfg["lanzador"] = leer(pl)
            except Exception:
                pass
            stamp = max(stamp, pl.stat().st_mtime_ns)
        lan = None   # estado del lanzador automatico: cambia cada pocos segundos, NO entra en el sello (no fuerza repintar la pagina)
        pe = self.datos / "lanzador_estado.json"
        if pe.exists():
            try:
                lan = leer(pe)
            except Exception:
                pass
        esc_cfg = {"automatico": escalado_automatico(), "pendientes": sum(1 for d in items if pendiente_video(d))}
        return {"items": items, "config": cfg, "stamp": str(stamp), "lanzador": lan,
                "escalado": esc_cfg, "escalada": estado_escalada(self.datos), "ahora": __import__("time").time()}

    def escribir_doc(self, ruta, op, data):
        m = re.fullmatch(r"(items|config)/([A-Za-z0-9_.\-]+)", ruta)
        if not m:
            raise ValueError("ruta no valida")
        p = self.datos / m.group(1) / f"{m.group(2)}.json"
        with LOCK:
            actual = leer(p) if p.exists() else {}
            nuevo = dict(data) if op == "set" else {**actual, **data}
            nuevo.pop("id", None)
            escribir(p, nuevo)

    def listar_proyectos(self):
        """Proyectos con mesa (carpetas hermanas con _mesa_local/items), ordenados por fecha de inicio de la mesa."""
        out = []
        for d in sorted(self.proyecto.parent.iterdir()):
            it = d / "_mesa_local" / "items"
            if not it.is_dir():
                continue
            try:
                ini = (d / "_mesa_local").stat().st_ctime   # creacion (Windows)
                fich = list(it.glob("*.json"))
                video = fin = esc = 0
                ult = 0
                ahora = __import__("time").time()
                for f in fich:
                    ult = max(ult, f.stat().st_mtime)
                    es_toma = re.fullmatch(r"V_T\d+(?:_H\d+)?", f.stem)   # tomas reales (no variantes de prueba ni VO)
                    if es_toma:
                        video += 1
                    if es_toma or re.fullmatch(r"V_T\d+_VO", f.stem):
                        try:
                            dd = leer(f)
                            if es_toma and dd.get("final"):
                                fin += 1
                            e = dd.get("escalando")
                            if e and ahora - float(e.get("desde", 0)) < 1800:   # escalando/convirtiendo ahora (menos de 30 min)
                                esc += 1
                        except Exception:
                            pass
                out.append({"nombre": d.name, "inicio": ini, "ultimo": ult, "tomas": video, "terminadas": fin, "escalando": esc,
                            "activo": d.resolve() == self.proyecto})
            except Exception:
                continue
        out.sort(key=lambda x: x["inicio"])
        return out

    def promover(self, item, v):
        """Una variante aprobada (V_T21F, V_T05B...) pasa a ser la toma real: su clip se anade como version nueva APROBADA de la tarjeta V_T## y aprobados.py lo deja en APROBADOS_1080.
        Las variantes no se sincronizan solas (asi las tarjetas de prueba no pisan la oficial): hay que promoverlas a proposito."""
        import time as _t
        m = re.fullmatch(r"V_T(\d+)([A-Za-z][A-Za-z0-9]*)", item)
        if not m:
            raise ValueError("solo se promueven las variantes (V_T21F, V_T05B...)")
        real = f"V_T{m.group(1)}"
        pv, pr = self.datos / "items" / f"{item}.json", self.datos / "items" / f"{real}.json"
        if not pv.exists() or not pr.exists():
            raise ValueError(f"falta la tarjeta {item if not pv.exists() else real}")
        with LOCK:
            dv, dr = leer(pv), leer(pr)
            res = [r for r in dv.get("resultados", []) if int(r.get("v", 0)) == int(v)]
            if not res:
                raise ValueError(f"{item} no tiene la version v{v}")
            r = dict(res[0])
            if not (self.proyecto / str(r.get("path", ""))).exists():
                raise ValueError("falta el archivo del clip")
            nv = max([int(x.get("v", 0)) for x in dr.get("resultados", [])] + [0]) + 1
            r.update({"v": nv, "estado": "aprobado", "origen": f"variante {item} v{v}", "nota": f"Promovida desde la variante {item} (v{v}) por Anton."})
            r.pop("final", None)
            dr.setdefault("resultados", []).append(r)
            dr["upd"] = int(_t.time() * 1000)
            for x in dv["resultados"]:
                if int(x.get("v", 0)) == int(v):
                    x["promovida_a"] = f"{real} v{nv}"
            dv["upd"] = int(_t.time() * 1000)
            escribir(pr, dr)
            escribir(pv, dv)
        return real, nv

    # ---- contador de tiempo (estimado, no perfecto): la pagina manda cada ~30 s los segundos en que Anton estuvo ACTIVO en una fase/toma
    def tiempo_sumar(self, fase, item, seg):
        """Suma seg (como mucho 120 por aviso) a la fase y a la toma, y al dia de hoy. Fichero <proyecto>/_mesa_local/tiempos.json (no es de items/ ni config/: no repinta la pagina)."""
        import time as _t
        seg = max(0, min(int(seg), 120))
        fase = re.sub(r"[^A-Za-z0-9_\-]", "", str(fase))[:40] or "sin_fase"
        item = re.sub(r"[^A-Za-z0-9_\-]", "", str(item))[:60]
        if not seg:
            return
        hoy = _t.strftime("%Y-%m-%d")
        p = self.datos / "tiempos.json"
        with LOCK:
            d = leer(p) if p.exists() else {}
            fa = d.setdefault("fases", {})
            fa[fase] = fa.get(fase, 0) + seg
            di = d.setdefault("dias", {}).setdefault(hoy, {})
            di[fase] = di.get(fase, 0) + seg
            if item:
                to = d.setdefault("tomas", {})
                to[item] = to.get(item, 0) + seg
            escribir(p, d)

    def tiempos_resumen(self):
        """Resumen del proyecto activo (por fase, hoy, tomas que mas tiempo llevaron) y totales de TODAS las mesas (carpetas hermanas con tiempos.json)."""
        import time as _t
        hoy = _t.strftime("%Y-%m-%d")
        nombres = {}
        orden = []
        pf = self.datos / "config" / "fases.json"
        if pf.exists():
            try:
                for f in leer(pf).get("lista", []):
                    nombres[f["id"]] = f.get("nombre", f["id"])
                    orden.append(f["id"])
            except Exception:
                pass
        p = self.datos / "tiempos.json"
        d = leer(p) if p.exists() else {}
        fases = d.get("fases", {})
        dia = d.get("dias", {}).get(hoy, {})
        ids = orden + [k for k in fases if k not in orden]
        lista = [{"id": k, "nombre": nombres.get(k, k), "seg": fases.get(k, 0), "hoy": dia.get(k, 0)} for k in ids if fases.get(k, 0) or dia.get(k, 0)]
        tomas = sorted(d.get("tomas", {}).items(), key=lambda kv: -kv[1])[:6]
        tit = {}
        for k, _ in tomas:
            try:
                tit[k] = leer(self.datos / "items" / f"{k}.json").get("titulo", k)
            except Exception:
                tit[k] = k
        todos = []
        for q in sorted(self.proyecto.parent.iterdir()):
            pt = q / "_mesa_local" / "tiempos.json"
            if not pt.is_file():
                continue
            try:
                dq = leer(pt)
            except Exception:
                continue
            fq = dq.get("fases", {})
            todos.append({"nombre": q.name, "seg": sum(fq.values()), "hoy": sum(dq.get("dias", {}).get(hoy, {}).values()),
                          "fases": fq, "activo": q.resolve() == self.proyecto})
        return {"proyecto": self.proyecto.name, "total": sum(fases.values()), "hoy": sum(dia.values()), "fases": lista,
                "tomas": [{"id": k, "titulo": tit[k], "seg": s} for k, s in tomas], "todos": todos}

    def thumb(self, rel, w):
        """Miniatura JPEG en cache (_mesa_local/_thumbs). Las listas laterales cargan 100+ imagenes de 1-3 MB para pintar 44 px: con esto pesan ~5 KB.
        Devuelve None si no es imagen o no hay Pillow (entonces se sirve el original)."""
        src = self.resolver(rel)
        if not src or src.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
            return None
        try:
            from PIL import Image
            import hashlib
            st = src.stat()
            clave = hashlib.sha1(f"{src}|{st.st_size}|{st.st_mtime_ns}|{w}".encode("utf-8")).hexdigest()[:20]
            dst = self.proyecto / "_mesa_local" / "_thumbs" / f"{clave}.jpg"
            if not dst.exists():
                dst.parent.mkdir(parents=True, exist_ok=True)
                with Image.open(src) as im:
                    im = im.convert("RGB")
                    im.thumbnail((w, w * 2))
                    tmp = dst.with_suffix(".tmp")
                    im.save(tmp, "JPEG", quality=80)
                    tmp.replace(dst)
            return dst
        except Exception:
            return None

    def resolver(self, rel):
        rel = unquote(rel).lstrip("/")
        if not rel or ".." in Path(rel).parts:
            return None
        for base in (self.media, self.proyecto):
            p = (base / rel).resolve()
            if base in p.parents and p.is_file():
                return p
        return None


class _RfileContada:
    """Envuelve la lectura del cuerpo de una peticion para saber CUANTO se ha leido.

    Con protocol_version = HTTP/1.1 la conexion sigue abierta despues de responder: si un endpoint
    responde sin leer el cuerpo que anuncia el cliente, esos bytes se leen como la SIGUIENTE peticion
    y el servidor contesta un 501 con una linea rara). El servidor usa esto para descartar lo que
    sobra, sin cambiar como leen los endpoints.
    """

    def __init__(self, f):
        self.f = f
        self.leido = 0

    def read(self, n=-1):
        b = self.f.read(n)
        self.leido += len(b)
        return b

    def read1(self, n=-1):
        b = self.f.read1(n)
        self.leido += len(b)
        return b

    def readline(self):
        b = self.f.readline()
        self.leido += len(b)
        return b

    def __getattr__(self, k):
        return getattr(self.f, k)


class Handler(BaseHTTPRequestHandler):
    mesa = None
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            b = (AQUI / "index_local.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b)
            return
        if u.path == "/api/state":
            return self._json(self.mesa.estado())
        if u.path == "/api/proyectos":
            return self._json({"proyectos": self.mesa.listar_proyectos(), "activo": self.mesa.proyecto.name})
        if u.path == "/api/guion":
            sys.path.insert(0, str(AQUI))
            from transcribir_tomas import informe_guion
            return self._json(informe_guion(self.mesa.proyecto))
        if u.path == "/api/tiempos":
            return self._json(self.mesa.tiempos_resumen())
        if u.path == "/api/version":
            return self._json(version_info())
        if u.path == "/api/thumb":
            q = parse_qs(u.query)
            rel = (q.get("p") or [""])[0]
            try:
                w = max(40, min(int((q.get("w") or ["120"])[0]), 600))
            except ValueError:
                w = 120
            p = self.mesa.thumb(rel, w) or self.mesa.resolver(rel)
        else:
            p = self.mesa.resolver(u.path)
        if not p:
            return self._json({"error": "no existe", "ruta": u.path}, 404)
        size = p.stat().st_size
        ctype = mimetypes.guess_type(str(p))[0] or "application/octet-stream"
        rng = self.headers.get("Range")
        ini, fin, code = 0, size - 1, 200
        if rng:
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", rng.strip())
            if m:
                if m.group(1):
                    ini = int(m.group(1))
                    fin = int(m.group(2)) if m.group(2) else size - 1
                elif m.group(2):
                    ini = max(0, size - int(m.group(2)))
                fin = min(fin, size - 1)
                if ini > fin:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                code = 206
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(fin - ini + 1))
        self.send_header("Cache-Control", "no-cache")
        if code == 206:
            self.send_header("Content-Range", f"bytes {ini}-{fin}/{size}")
        self.end_headers()
        if self.command == "HEAD":
            return
        try:
            with open(p, "rb") as f:
                f.seek(ini)
                resto = fin - ini + 1
                while resto > 0:
                    b = f.read(min(1 << 20, resto))
                    if not b:
                        break
                    self.wfile.write(b)
                    resto -= len(b)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    do_HEAD = do_GET

    def do_POST(self):
        # envuelve la lectura del cuerpo: si el endpoint no se lo come entero, se descarta aqui para no envenenar la conexion
        try:
            declarado = int(self.headers.get("Content-Length", "0"))
        except Exception:
            declarado = 0
        rfile, self.rfile = self.rfile, _RfileContada(self.rfile)
        try:
            self._handle_post()
        finally:
            sobra = declarado - getattr(self.rfile, "leido", 0)
            self.rfile = rfile
            if sobra > 0:
                try:
                    while sobra > 0:
                        b = rfile.read(min(1 << 16, sobra))
                        if not b:
                            break
                        sobra -= len(b)
                except Exception:
                    self.close_connection = True
            if (self.headers.get("Transfer-Encoding") or "").lower() != "":
                self.close_connection = True   # cuerpo por trozos: BaseHTTPRequestHandler no lo desenrolla, mejor cerrar

    def _handle_post(self):
        u = urlparse(self.path)
        if u.path == "/api/apagar":
            # boton «Apagar mesa»: crea _mesa_local/STOP (para las tandas de generar_tomas.py), responde y mata el servidor con todos sus procesos hijos
            try:
                (self.mesa.proyecto / "_mesa_local" / "STOP").write_text("apagar", encoding="utf-8")
            except Exception:
                pass
            self._json({"ok": True})

            def _fin():
                import subprocess
                import time
                time.sleep(0.6)
                if os.name == "nt":
                    subprocess.Popen(["taskkill", "/PID", str(os.getpid()), "/T", "/F"], creationflags=0x08000000)
                os._exit(0)
            threading.Thread(target=_fin, daemon=True).start()
            return
        if u.path == "/api/subir":
            # sube un video/imagen generado fuera (p. ej. Flow) a TOMAS/FLOW/<titulo>/<nombre>; sin limite de tamano
            q = parse_qs(u.query)
            tit = re.sub(r"[^A-Za-z0-9_\-]", "_", q.get("titulo", ["x"])[0]) or "x"
            nombre = re.sub(r"[^A-Za-z0-9_.\-]", "_", q.get("nombre", ["clip.mp4"])[0]) or "clip.mp4"
            carpeta = self.mesa.proyecto / "TOMAS" / "FLOW" / tit
            carpeta.mkdir(parents=True, exist_ok=True)
            dst = carpeta / nombre
            k = 1
            while dst.exists():
                dst = carpeta / f"{dst.stem.split('__')[0]}__{k}{dst.suffix}"
                k += 1
            try:
                n = int(self.headers.get("Content-Length", "0"))
                resto = n
                with open(dst, "wb") as f:
                    while resto > 0:
                        b = self.rfile.read(min(1 << 20, resto))
                        if not b:
                            break
                        f.write(b)
                        resto -= len(b)
                if resto > 0:
                    dst.unlink(missing_ok=True)
                    return self._json({"error": "subida incompleta"}, 400)
            except Exception as e:
                return self._json({"error": str(e)}, 500)
            return self._json({"ok": True, "path": dst.relative_to(self.mesa.proyecto).as_posix(), "bytes": n})
        if u.path == "/api/mapa-imagen":
            # genera MAPA_PLANOS.png/.jpg (una sola imagen con todos los planos) y MAPA_PLANOS.html
            import subprocess
            try:
                r = subprocess.run([sys.executable, str(AQUI / "mapa_planos.py"), "--imagen"], cwd=str(self.mesa.proyecto),
                                   capture_output=True, text=True, timeout=600)
            except Exception as e:
                return self._json({"error": str(e)}, 500)
            if r.returncode != 0:
                return self._json({"error": (r.stderr or r.stdout)[-600:]}, 500)
            png, jpg = self.mesa.proyecto / "MAPA_PLANOS.png", self.mesa.proyecto / "MAPA_PLANOS.jpg"
            return self._json({"ok": True, "png": "MAPA_PLANOS.png", "jpg": "MAPA_PLANOS.jpg", "mb_png": round(png.stat().st_size / 1e6, 1),
                               "mb_jpg": round(jpg.stat().st_size / 1e6, 1), "salida": r.stdout.strip()[-300:]})
        if u.path == "/api/promover":
            try:
                n = int(self.headers.get("Content-Length", "0"))
                c = json.loads(self.rfile.read(n).decode("utf-8"))
                real, nv = self.mesa.promover(str(c.get("item", "")), int(c.get("v", 0)))
                if escalado_automatico():
                    from aprobados import sincronizar_en_hilo
                    sincronizar_en_hilo(self.mesa.proyecto, real)
            except Exception as e:
                return self._json({"error": str(e)}, 400)
            return self._json({"ok": True, "toma": real, "v": nv})
        if u.path == "/api/escalado":
            # interruptor del PC: automatico = se escala al aprobar; apagado = solo con el boton «Escalar todos»
            try:
                n = int(self.headers.get("Content-Length", "0"))
                c = json.loads(self.rfile.read(n).decode("utf-8"))
                v = cambiar_escalado_automatico(bool(c.get("automatico")))
            except Exception as e:
                return self._json({"error": str(e)}, 400)
            return self._json({"ok": True, "automatico": v})
        if u.path == "/api/escalar-todos":
            # escala en secuencia (una detras de otra) todas las tomas con clip aprobado; las al dia se saltan
            if not lanzar_escalada(self.mesa, self.server.server_address[1]):
                return self._json({"error": "ya hay una escalada en curso"}, 409)
            return self._json({"ok": True})
        if u.path == "/api/uso":
            # eventos de uso de la pagina (clics, cambios, errores, controles ofrecidos, notas): solo etiquetas y longitudes, nunca contenido
            try:
                n = int(self.headers.get("Content-Length", "0"))
                c = json.loads(self.rfile.read(n).decode("utf-8"))
                sys.path.insert(0, str(AQUI))
                import uso_log
                for ev in (c.get("eventos") or [])[:300]:
                    if isinstance(ev, dict) and ev.get("e"):
                        e = dict(ev)
                        nombre = str(e.pop("e"))[:30]
                        e.pop("ts", None)
                        uso_log.log(nombre, proyecto=self.mesa.proyecto, origen="web", ses=str(c.get("ses", ""))[:20], **{str(k)[:20]: (v[:300] if isinstance(v, str) else v) for k, v in e.items()})
            except Exception as ex:
                return self._json({"error": str(ex)}, 400)
            return self._json({"ok": True})
        if u.path == "/api/tiempo":
            try:
                n = int(self.headers.get("Content-Length", "0"))
                c = json.loads(self.rfile.read(n).decode("utf-8"))
                self.mesa.tiempo_sumar(c.get("fase", ""), c.get("item", ""), c.get("seg", 0))
            except Exception as e:
                return self._json({"error": str(e)}, 400)
            return self._json({"ok": True})
        if u.path == "/api/proyecto-nuevo":
            # crea un proyecto nuevo (carpeta hermana) copiando plantilla_proyecto; no lo activa (eso lo hace /api/proyecto)
            try:
                import shutil
                n = int(self.headers.get("Content-Length", "0"))
                nombre = json.loads(self.rfile.read(n).decode("utf-8")).get("nombre", "").strip()
                if not re.fullmatch(r"[A-Za-z0-9_\-]{1,40}", nombre):
                    return self._json({"error": "usa solo letras, numeros, - y _ (ej. V700)"}, 400)
                dest = self.mesa.proyecto.parent / nombre
                if dest.exists():
                    return self._json({"error": "ya existe un proyecto con ese nombre"}, 409)
                shutil.copytree(AQUI / "plantilla_proyecto", dest)
            except Exception as e:
                return self._json({"error": str(e)}, 400)
            return self._json({"ok": True, "nombre": nombre})
        if u.path == "/api/proyecto":
            # cambia el proyecto activo en vivo (solo carpetas hermanas con mesa); las tareas ya lanzadas conservan su ruta
            try:
                n = int(self.headers.get("Content-Length", "0"))
                nombre = json.loads(self.rfile.read(n).decode("utf-8")).get("nombre", "")
                if not re.fullmatch(r"[A-Za-z0-9_\-]+", nombre):
                    return self._json({"error": "nombre no valido"}, 400)
                dest = self.mesa.proyecto.parent / nombre
                if not (dest / "_mesa_local" / "items").is_dir():
                    return self._json({"error": "ese proyecto no tiene mesa"}, 404)
                Handler.mesa = Mesa(dest)
            except Exception as e:
                return self._json({"error": str(e)}, 400)
            return self._json({"ok": True, "activo": nombre})
        m = re.fullmatch(r"/api/doc/(.+)", u.path)
        if not m:
            return self._json({"error": "ruta"}, 404)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            cuerpo = json.loads(self.rfile.read(n).decode("utf-8"))
            ruta = unquote(m.group(1))
            data = cuerpo.get("data", {})
            sin_sync = bool(data.pop("_sin_sync", False)) if isinstance(data, dict) else True
            self.mesa.escribir_doc(ruta, cuerpo.get("op", "update"), data)
            try:
                sys.path.insert(0, str(AQUI))
                import uso_log
                resumen = {}
                if isinstance(data, dict):
                    for k, v in data.items():
                        resumen[k] = len(v) if isinstance(v, str) else ("n=%d" % len(v) if isinstance(v, (list, dict)) else v if isinstance(v, (bool, int, float)) and k in ("estado", "reabierta", "pedir_prompt", "compuerta_saltada") else "")
                    if isinstance(data.get("resultados"), list):
                        resumen["estados_res"] = ",".join(str(r.get("estado", ""))[:4] for r in data["resultados"] if isinstance(r, dict))[:60]
                    for k in ("estado", "destino_elegido", "intencion_estado", "ruta"):
                        if isinstance(data.get(k), str):
                            resumen[k] = data[k]
                uso_log.log("guardado", proyecto=self.mesa.proyecto, origen="servidor", ruta=ruta[:60], op=cuerpo.get("op", "update"), campos=resumen)
            except Exception:
                pass
            mm = re.fullmatch(r"items/(V_T\d+(?:_H\d+|_VO)?)", ruta)   # tambien las variantes de hook (V_T01_H3)
            if mm and not sin_sync and isinstance(data, dict) and "resultados" in data and escalado_automatico():
                # un clip aprobado (o subido desde Flow) pasa solo a APROBADOS_1080/<Vxx>_T##.mp4 (aprobados.py)
                # Con el interruptor «Escalado auto» apagado NO se escala: se queda aprobado y lo procesa
                # el boton «Escalar todos», en secuencia, cuando la GPU este libre.
                sys.path.insert(0, str(AQUI))
                from aprobados import sincronizar_en_hilo
                sincronizar_en_hilo(self.mesa.proyecto, mm.group(1))
            mi = re.fullmatch(r"items/([A-Za-z0-9_]+)", ruta)
            if mi and not mm and not sin_sync and isinstance(data, dict) and "resultados" in data:
                # una imagen aprobada (selfie, hoja, escenario, paquete) pasa sola a CAST/ o ENV/ (aprobados_imagenes.py)
                sys.path.insert(0, str(AQUI))
                from aprobados_imagenes import sincronizar_en_hilo as sincronizar_imagen_en_hilo
                sincronizar_imagen_en_hilo(self.mesa.proyecto, mi.group(1))
        except Exception as e:
            try:
                sys.path.insert(0, str(AQUI))
                import uso_log
                uso_log.log("error_servidor", proyecto=self.mesa.proyecto, origen="servidor", ruta=m.group(1)[:60], msg=str(e)[:200])
            except Exception:
                pass
            return self._json({"error": str(e)}, 400)
        self._json({"ok": True})


class Servidor(ThreadingHTTPServer):
    allow_reuse_address = False   # en Windows SO_REUSEADDR deja arrancar dos servidores en el mismo puerto (y contesta el viejo)
    daemon_threads = True

    def handle_error(self, request, client_address):
        # el navegador cierra o aborta conexiones (pestanas, recargas, video que salta): no es un fallo del servidor
        exc = sys.exc_info()[1]
        if isinstance(exc, (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


_VER = {"t": 0, "d": {}}


def version_info():
    """Version instalada de las herramientas y si hay una nueva en el repo (git fetch, como mucho cada 30 min; sin red no pasa nada)."""
    import subprocess, time as _t
    raiz = AQUI.parents[1]
    if _t.time() - _VER["t"] < 1800 and _VER["d"]:
        return _VER["d"]
    d = {"version": "?", "nueva": False}
    try:
        d["version"] = (raiz / "VERSION").read_text(encoding="utf-8").strip()
        subprocess.run(["git", "-C", str(raiz), "fetch", "--quiet"], capture_output=True, timeout=20)
        n = subprocess.run(["git", "-C", str(raiz), "rev-list", "--count", "HEAD..@{u}"], capture_output=True, text=True, timeout=10).stdout.strip()
        d["nueva"] = n.isdigit() and int(n) > 0
        d["pendientes"] = int(n) if n.isdigit() else 0
        if d["nueva"]:
            v = subprocess.run(["git", "-C", str(raiz), "show", "@{u}:VERSION"], capture_output=True, text=True, timeout=10).stdout.strip()
            d["remota"] = v or "?"
    except Exception:
        pass
    _VER["t"], _VER["d"] = _t.time(), d
    return d


def vigilar_stt():
    """Cada ~20 s busca resultados de la tarjeta con dialogo que aun no tengan transcripcion (`stt`) y los transcribe en segundo plano (ElevenLabs, tiempos por palabra) para compararlos
    con lo que debian decir. Claude escribe los resultados directo a disco, asi que no se puede esperar a que la pagina guarde. Maximo 2 intentos por clip y 4 tarjetas a la vez por barrido."""
    import time as _t
    sys.path.insert(0, str(AQUI))
    intentos = {}
    while True:
        _t.sleep(20)
        try:
            from transcribir_tomas import transcribir_en_hilo
            m = Handler.mesa
            if not m:
                continue
            lanzadas = 0
            for f in sorted((m.datos / "items").glob("V_T*.json")):
                if lanzadas >= 4:
                    break
                d = leer(f)
                if not d.get("dialogo"):
                    continue
                for r in d.get("resultados", []):
                    ruta = str(r.get("path", ""))
                    if r.get("stt") or not re.search(r"\.(mp4|mov|webm)$", ruta, re.I) or not (m.proyecto / ruta).exists():
                        continue
                    k = (str(m.proyecto), f.stem, r.get("v"))
                    if intentos.get(k, 0) >= 2:
                        continue
                    intentos[k] = intentos.get(k, 0) + 1
                    transcribir_en_hilo(m.proyecto, f.stem)
                    lanzadas += 1
                    break
        except Exception:
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proyecto", default=".")
    ap.add_argument("--puerto", type=int, default=8765)
    ap.add_argument("--no-abrir", action="store_true")
    a = ap.parse_args()
    Handler.mesa = Mesa(a.proyecto)
    try:
        srv = Servidor(("127.0.0.1", a.puerto), Handler)
    except OSError:
        print(f"El puerto {a.puerto} ya esta en uso: probablemente la mesa ya esta abierta en http://127.0.0.1:{a.puerto}")
        if not a.no_abrir:
            webbrowser.open(f"http://127.0.0.1:{a.puerto}")
        return
    url = f"http://127.0.0.1:{a.puerto}"
    print(f"Mesa de prompts local: {url}   (proyecto: {Handler.mesa.proyecto})   Ctrl+C para cerrar")
    print("Escalado automatico (al aprobar): " + ("ENCENDIDO" if escalado_automatico() else "APAGADO, se escala con el boton «Escalar todos» de la barra")
          + "  - interruptor en la barra superior de la mesa")
    try:
        (Handler.mesa.proyecto / "_mesa_local" / "STOP").unlink()  # un STOP de una parada anterior no debe bloquear la nueva sesion
    except Exception:
        pass
    threading.Thread(target=vigilar_stt, daemon=True).start()
    try:
        import uso_log
        uso_log.log("servidor_inicio", proyecto=Handler.mesa.proyecto, origen="servidor", puerto=a.puerto)
    except Exception:
        pass
    if not a.no_abrir:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
