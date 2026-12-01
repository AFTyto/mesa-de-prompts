r"""Compara varios videos del MISMO clip lado a lado (p. ej. 360p | Comfy | script) con un solo play, fotograma a fotograma y zoom comun.
Uso:  python comparar.py "360p=ruta\a.mp4" "Comfy=ruta\b.mp4" "Script=ruta\c.mp4" [--puerto 8772] [--no-abrir]
  Cada argumento es  etiqueta=ruta.  Abre http://127.0.0.1:8772 . Solo libreria estandar; copia los videos a _comparacion/ (con nombre corto).
En la pagina: espacio = play/pausa, flechas = +-1 fotograma, rueda del raton = zoom, mover el raton = elegir la zona que se amplia en todos."""
import argparse
import http.server
import json
import re
import shutil
import webbrowser
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DEST = AQUI / "_comparacion"

PAGINA = """<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Comparar escalados</title><style>
body{margin:0;background:#101415;color:#e8eeea;font-family:system-ui,Segoe UI,sans-serif}
#bar{position:sticky;top:0;z-index:5;background:#182022;padding:8px 14px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;border-bottom:1px solid #2c373b}
button{background:#1f6f54;color:#fff;border:0;border-radius:6px;padding:6px 12px;cursor:pointer}input[type=range]{accent-color:#3fbf8f}
#g{display:grid;grid-template-columns:repeat(%N%,1fr);gap:8px;padding:8px}
.p{background:#000;border-radius:6px;overflow:hidden;position:relative}.p h3{margin:0;padding:5px 8px;font-size:13px;background:#182022}
.v{overflow:hidden;height:calc(100vh - 120px);display:flex;justify-content:center;background:#000}
video{height:100%;transform-origin:50% 50%;display:block}small{color:#9aa8a0}
</style></head><body>
<div id="bar"><button id="pp">Play / pausa</button><button id="m">&minus;1 f</button><button id="mm">+1 f</button>
<input id="t" type="range" min="0" max="1000" value="0" style="flex:1;min-width:200px"><span id="tt"></span>
<label>Zoom <input id="z" type="range" min="1" max="6" step="0.1" value="1"></label><span id="zz">1x</span>
<label>Velocidad <select id="sp"><option>1</option><option>0.5</option><option>0.25</option></select></label>
<small>espacio = play · flechas = fotograma · rueda = zoom · mueve el ratón para elegir la zona</small></div>
<div id="g">%PANELES%</div>
<script>
const V=[...document.querySelectorAll('video')],FPS=%FPS%;let z=1;
const $=i=>document.getElementById(i);
V.forEach((v,i)=>{v.muted=i!==%AUDIO%;v.loop=false;v.onloadedmetadata=()=>{const e=v.parentElement.parentElement.querySelector('.d');e.textContent=v.videoWidth+'x'+v.videoHeight}});
const M=V[0];
function play(){V.forEach(v=>v.play())}function pause(){V.forEach(v=>v.pause())}
function ir(t){V.forEach(v=>{v.currentTime=Math.max(0,Math.min(t,v.duration||t))})}
$('pp').onclick=()=>M.paused?(ir(M.currentTime),play()):pause();
$('m').onclick=()=>{pause();ir(M.currentTime-1/FPS)};$('mm').onclick=()=>{pause();ir(M.currentTime+1/FPS)};
$('t').oninput=e=>{pause();ir(M.duration*e.target.value/1000)};
$('sp').onchange=e=>V.forEach(v=>v.playbackRate=+e.target.value);
M.ontimeupdate=()=>{$('t').value=1000*M.currentTime/(M.duration||1);$('tt').textContent=M.currentTime.toFixed(2)+' s';V.forEach(v=>{if(!M.paused&&Math.abs(v.currentTime-M.currentTime)>0.08)v.currentTime=M.currentTime})};
function zoom(n){z=Math.max(1,Math.min(6,n));$('z').value=z;$('zz').textContent=z.toFixed(1)+'x';V.forEach(v=>v.style.transform='scale('+z+')')}
$('z').oninput=e=>zoom(+e.target.value);
document.querySelectorAll('.v').forEach(c=>{c.onmousemove=e=>{const r=c.getBoundingClientRect(),x=100*(e.clientX-r.left)/r.width,y=100*(e.clientY-r.top)/r.height;V.forEach(v=>v.style.transformOrigin=x+'% '+y+'%')};
 c.onwheel=e=>{e.preventDefault();zoom(z+(e.deltaY<0?0.3:-0.3))}});
addEventListener('keydown',e=>{if(e.code==='Space'){e.preventDefault();$('pp').click()}if(e.code==='ArrowLeft'){e.preventDefault();$('m').click()}if(e.code==='ArrowRight'){e.preventDefault();$('mm').click()}});
</script></body></html>"""


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(DEST), **k)

    def log_message(self, *a):
        pass

    def send_head(self):  # con soporte de Range para poder buscar dentro de los videos
        r = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        ruta = Path(self.translate_path(self.path))
        if not r or not ruta.is_file():
            return super().send_head()
        tam = ruta.stat().st_size
        ini = int(r.group(1) or 0)
        fin = int(r.group(2)) if r.group(2) else tam - 1
        f = open(ruta, "rb")
        f.seek(ini)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(str(ruta)))
        self.send_header("Content-Range", f"bytes {ini}-{fin}/{tam}")
        self.send_header("Content-Length", str(fin - ini + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        self._resto = fin - ini + 1
        return f

    def copyfile(self, source, outputfile):
        n = getattr(self, "_resto", None)
        if n is None:
            return super().copyfile(source, outputfile)
        while n > 0:
            b = source.read(min(1 << 20, n))
            if not b:
                break
            outputfile.write(b)
            n -= len(b)
        self._resto = None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("videos", nargs="+", help="etiqueta=ruta")
    ap.add_argument("--puerto", type=int, default=8772)
    ap.add_argument("--fps", type=float, default=24)
    ap.add_argument("--no-abrir", action="store_true")
    a = ap.parse_args()
    DEST.mkdir(exist_ok=True)
    paneles = []
    for i, x in enumerate(a.videos):
        etq, _, ruta = x.partition("=")
        nombre = f"v{i}.mp4"
        shutil.copy2(ruta, DEST / nombre)
        paneles.append(f'<div class="p"><h3>{etq} <small class="d"></small></h3><div class="v"><video src="{nombre}" preload="auto" playsinline></video></div></div>')
    (DEST / "index.html").write_text(PAGINA.replace("%N%", str(len(paneles))).replace("%PANELES%", "".join(paneles)).replace("%FPS%", str(a.fps)).replace("%AUDIO%", "-1"), encoding="utf-8")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", a.puerto), H)
    url = f"http://127.0.0.1:{a.puerto}/"
    print("Comparacion en", url, "(Ctrl+C para cerrar)", flush=True)
    if not a.no_abrir:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
