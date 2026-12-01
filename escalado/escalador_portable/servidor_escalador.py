r"""Pagina local para probar el escalador: sube un video 360p/720p desde el navegador y lo lleva a 1080.
Uso:  python servidor_escalador.py [--puerto 8770]   (o ABRIR_ESCALADOR.bat en Windows)  -> abre http://127.0.0.1:8770
Solo libreria estandar de Python; el trabajo lo hace escalar.py (que prepara su propio .venv la primera vez).
Carpetas: _web/entrada (lo subido) y _web/salida (lo escalado)."""
import argparse
import http.server
import json
import os
import re
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

AQUI = Path(__file__).resolve().parent
ENT, SAL = AQUI / "_web" / "entrada", AQUI / "_web" / "salida"
ENT.mkdir(parents=True, exist_ok=True)
SAL.mkdir(parents=True, exist_ok=True)
TRABAJOS = {}  # nombre -> {"estado": ..., "mensaje": ...}


def limpio(n):
    return re.sub(r"[^\w.\- ]", "_", os.path.basename(n))[:120] or "video.mp4"


def lanzar(nombre, motor):
    ent, sal, est = ENT / nombre, SAL / (Path(nombre).stem + "_1080.mp4"), SAL / (nombre + ".estado.json")
    TRABAJOS[nombre] = {"estado": "trabajando", "mensaje": "preparando (la primera vez instala librerias, 1-3 min)", "salida": sal.name}
    est.unlink(missing_ok=True)

    def run():
        p = subprocess.run([sys.executable, str(AQUI / "escalar.py"), str(ent), "-o", str(sal), "--estado", str(est), "--motor", motor], capture_output=True, text=True, errors="replace")
        ult = ([l for l in (p.stdout or "").splitlines() if l.strip()] or ["(sin salida)"])[-1]
        TRABAJOS[nombre].update({"estado": "listo" if ult.startswith("OK") and p.returncode == 0 else "error", "mensaje": ult})

    threading.Thread(target=run, daemon=True).start()


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, o, c=200):
        b = json.dumps(o, ensure_ascii=False).encode()
        self.send_response(c)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _fichero(self, ruta):
        if not ruta.is_file():
            return self._json({"error": "no existe"}, 404)
        tam = ruta.stat().st_size
        ini, fin, cod = 0, tam - 1, 200
        r = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        if r:
            ini = int(r.group(1) or 0)
            fin = int(r.group(2)) if r.group(2) else tam - 1
            cod = 206
        self.send_response(cod)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(fin - ini + 1))
        if cod == 206:
            self.send_header("Content-Range", f"bytes {ini}-{fin}/{tam}")
        self.end_headers()
        with open(ruta, "rb") as f:
            f.seek(ini)
            resto = fin - ini + 1
            while resto > 0:
                b = f.read(min(1 << 20, resto))
                if not b:
                    break
                self.wfile.write(b)
                resto -= len(b)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            b = (AQUI / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            return self.wfile.write(b)
        if u.path == "/estado":
            n = parse_qs(u.query).get("f", [""])[0]
            t = dict(TRABAJOS.get(n, {"estado": "desconocido"}))
            try:
                t["progreso"] = json.loads((SAL / (n + ".estado.json")).read_text(encoding="utf-8"))
            except Exception:
                pass
            return self._json(t)
        if u.path.startswith("/entrada/"):
            return self._fichero(ENT / limpio(unquote(u.path[9:])))
        if u.path.startswith("/salida/"):
            return self._fichero(SAL / limpio(unquote(u.path[8:])))
        self._json({"error": "no existe"}, 404)

    def do_POST(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/subir":
            n = limpio(q.get("nombre", ["video.mp4"])[0])
            largo = int(self.headers.get("Content-Length", 0))
            with open(ENT / n, "wb") as f:
                resto = largo
                while resto > 0:
                    b = self.rfile.read(min(1 << 20, resto))
                    if not b:
                        break
                    f.write(b)
                    resto -= len(b)
            return self._json({"nombre": n, "bytes": largo})
        if u.path == "/escalar":
            n = limpio(q.get("nombre", [""])[0])
            if not (ENT / n).exists():
                return self._json({"error": "primero sube el video"}, 400)
            lanzar(n, q.get("motor", ["auto"])[0])
            return self._json({"ok": True})
        self._json({"error": "no existe"}, 404)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--puerto", type=int, default=8770)
    ap.add_argument("--no-abrir", action="store_true")
    a = ap.parse_args()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", a.puerto), H)
    url = f"http://127.0.0.1:{a.puerto}/"
    print("Escalador abierto en", url, "(Ctrl+C para cerrar)", flush=True)
    if not a.no_abrir:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
