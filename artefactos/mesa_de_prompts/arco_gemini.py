r"""Mesa de prompts - ANALISIS UNICO DEL VIDEO COMPLETO por ESCENAS (se hace UNA vez, al inicio del proyecto, y acompana todo el proyecto).

Por que existe: la API de Gemini no recuerda entre llamadas, y mandarle el video entero en cada toma cuesta ~263 tokens por segundo. Se le manda UNA vez y su lectura se guarda como TEXTO
(barato de reenviar: 2-4k tokens) y como datos: _mesa_local/escenas.json. No se vuelve a generar mientras los cortes no cambien (se guarda su huella).
Parte de los cortes precisos de Anton hechos en Premiere (mapa_guion_cortes.json, que da las tomas y su tiempo): sin ellos no se lanza.

ESCENA = mismo espacio en el mismo lapso de tiempo (un video puede tener 1 o 100). Dentro de una escena el escenario es el mismo, pero el encuadre cambia por toma (plano mas cerrado,
otra profundidad de campo, un contraplano que ensena OTRO LADO del espacio): eso lo manda el original. Como copiamos 1:1, los errores de continuidad del original se heredan:
Gemini los marca (errores_original) con una decision recomendada (corregir si rompe lo que ve el espectador, ignorar si es sutil, preguntar si dudoso) y el director decide en la tarjeta.

Uso (desde trabajo/videos/<Vxx>/, con mapa_guion_cortes.json y el video completo del original):
    python <repo>\herramientas\artefactos\mesa_de_prompts\arco_gemini.py --dry          # NO llama: video elegido, peso, duracion, tomas y tokens aproximados
    python ...\arco_gemini.py [--video ruta.mp4] [--modelo gemini-3.5-flash]           # llama una vez; guarda CLIPS/mapa/ESCENAS.gemini.json + _mesa_local/escenas.json + arco en criterio_proyecto.md
    python ...\arco_gemini.py --forzar                                                  # repite (si cambiaron los cortes); conserva anclas y decisiones de las escenas y errores que no cambiaron
  Sin --forzar no repite mientras la huella de los cortes sea la misma. Si cambiaron, avisa y para.
Siembra en las tarjetas de cada toma: escena_id, escena_nombre y, si hay error del original, error_original {descripcion, gravedad, recomendada, decision:'' (la pone el director)}.
Si el video pesa mas de 18 MB se recodifica a 360p en CLIPS/mapa/_arco_360.mp4. Gasta una llamada con el video entero: se informa del coste real (tokens) al terminar.
La clave GEMINI_API_KEY se lee de .env del repo; nunca se imprime."""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import base64
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--video")
ap.add_argument("--modelo", default=os.environ.get("MESA_VISOR_MODELO", "gemini-3.5-flash"))
ap.add_argument("--dry", action="store_true")
ap.add_argument("--forzar", action="store_true")
ap.add_argument("--res", type=int, choices=[360, 540, 720], help="altura a la que se recodifica el video antes de enviarlo (por defecto 360 si pesa mas de 18 MB). Mas resolucion = mas fiable para errores sutiles")
ap.add_argument("--mediares", choices=["low", "medium", "high"], help="resolucion con la que Gemini tokeniza cada fotograma (mas alta = mas tokens)")
a = ap.parse_args()
PROY = pathlib.Path(".").resolve()
raiz = next((p for p in [PROY, *PROY.parents, pathlib.Path(__file__).resolve().parents[3]] if (p / ".env").exists()), None)   # el repo, si el proyecto vive fuera (p. ej. EDITS)
MAPA = PROY / "CLIPS" / "mapa"
SAL = MAPA / "ESCENAS.gemini.json"
ESC = PROY / "_mesa_local" / "escenas.json"


def clave():
    k = os.environ.get("GEMINI_API_KEY")
    if k:
        return k
    for l in (raiz / ".env").read_text(encoding="utf-8").splitlines():
        if l.startswith("GEMINI_API_KEY="):
            return l.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("falta GEMINI_API_KEY en .env")


def buscar_video():
    if a.video:
        return pathlib.Path(a.video)
    c = [p for d in ("REF", "CLIPS", ".") for p in (PROY / d).glob("*.mp4")]
    if not c:
        raise SystemExit("No encuentro el video completo: pasa --video ruta.mp4")
    return max(c, key=lambda p: p.stat().st_size)


def duracion(v):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(v)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0


def num(t):
    m = re.match(r"[TP](\d+)", str(t or ""))
    return int(m.group(1)) if m else None


cortes = json.loads((PROY / "mapa_guion_cortes.json").read_text(encoding="utf-8"))
huella = hashlib.sha1(json.dumps([[c["corte"], c["ini"], c["fin"]] for c in cortes]).encode()).hexdigest()[:12]
previo = json.loads(ESC.read_text(encoding="utf-8")) if ESC.is_file() else None
if previo and previo.get("cortes_huella") == huella and not a.forzar:
    raise SystemExit(f"Ya hay analisis de escenas para estos cortes ({ESC.name}, {previo.get('fecha')}): no se repite. Cambia los cortes o usa --forzar.")
if previo and previo.get("cortes_huella") != huella and not a.forzar and not a.dry:
    raise SystemExit("Los cortes cambiaron desde el analisis anterior: usa --forzar para repetirlo (se conservan anclas y decisiones).")
vid = buscar_video()
dur = duracion(vid)
mb = vid.stat().st_size / 1e6
print(f"Video: {vid.name} · {mb:.1f} MB · {dur:.0f} s · tomas (cortes de Premiere): {len(cortes)}")
print(f"Tokens de entrada aproximados: {int(dur * 263) + 2000} (video a ~263 por segundo); salida ~2.500. Precio segun {a.modelo}: se informa el real al terminar.")
if a.dry:
    raise SystemExit(0)
if mb > 18 or a.res:
    MAPA.mkdir(parents=True, exist_ok=True)
    pequeno = MAPA / f"_arco_{a.res or 360}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(vid), "-vf", f"scale=-2:{a.res or 360},fps=24", "-c:v", "libx264", "-crf", "32", "-preset", "veryfast", "-c:a", "aac", "-b:a", "64k", str(pequeno)], check=True)
    vid = pequeno
    print(f"Recodificado a {a.res or 360}p: {vid.stat().st_size / 1e6:.1f} MB")

lista = "\n".join(f"{c['corte']} {float(c['ini']):.1f}-{float(c['fin']):.1f} s ({c.get('tipo', '')})" for c in cortes)
prompt = ("Eres un analista de cine publicitario y de continuidad. Mira este anuncio drama COMPLETO (con su audio) y entiendelo como una historia. "
          "Las tomas del montaje (cortes exactos hechos a mano), con su tiempo en el video, son:\n" + lista + "\n\n"
          "1) ESCENAS. Una escena es el mismo espacio en el mismo lapso de tiempo (1 toma o muchas). Dentro de una escena el escenario es el mismo aunque el encuadre cambie "
          "(plano mas cerrado, otra profundidad de campo, un contraplano que ensena el otro lado del espacio: eso es un LADO de la escena). "
          "Las animaciones, b-roll o planos de recurso que se intercalan NO cortan una escena: si despues vuelve el mismo espacio en la misma secuencia, es LA MISMA escena y esos planos se listan en 'insertos'. "
          "Cubre todas las tomas, sin huecos ni solapes.\n"
          "2) ERRORES DEL ORIGINAL (muy importante, revisalo con atencion). Compara CADA toma con la anterior de su mismo lado y de su misma escena: si cambia algo del escenario que NO se explica por el encuadre "
          "(el fondo, la decoracion, la luz, la posicion o el color de un objeto, que un objeto aparezca o desaparezca, la ropa o el peinado de alguien, la posicion de un personaje), es un error. "
          "Revisa tambien cada toma por dentro: un glitch de generacion (el espacio se deforma o se transforma a mitad del clip, manos o caras raras, un objeto que cambia de forma). "
          "No marques cambios de encuadre normales. Si dudas, marcalo como 'dudoso' en vez de omitirlo.\n\n"
          "Devuelve SOLO un JSON en espanol:\n"
          "{\"historia\": \"5-8 frases: de que trata, quien es cada personaje y como termina\",\n"
          " \"escenas\": [{\"id\": \"E01\", \"desde\": \"T01\", \"hasta\": \"T04\", \"nombre\": \"nombre corto del lugar y momento\", \"espacio\": \"como es el lugar\", \"luz\": \"tipo de luz y hora\",\n"
          "   \"objetos_fijos\": [\"objetos y elementos que no cambian en toda la escena\"],\n"
          "   \"lados\": [{\"nombre\": \"principal\", \"tomas\": [\"T01\", \"T02\"], \"descripcion\": \"que se ve de fondo desde este lado\"}],\n"
          "   \"insertos\": [{\"toma\": \"T27\", \"descripcion\": \"animacion o b-roll intercalado\"}],\n"
          "   \"que_pasa\": \"1-2 frases\", \"tono\": \"emocion y tension\",\n"
          "   \"errores_original\": [{\"toma\": \"T03\", \"descripcion\": \"que es inconsistente y respecto a que toma\", \"gravedad\": \"rompe\" | \"sutil\" | \"dudoso\"}]}],\n"
          " \"personajes\": [{\"nombre\": \"...\", \"quiere\": \"...\", \"cambia\": \"como cambia de principio a fin\"}],\n"
          " \"giros\": [\"toma donde cambia algo importante y por que\"], \"dudas\": [\"lo que no se distingue\"]}\n"
          "gravedad 'rompe' = el espectador lo nota; 'sutil' = casi no se nota; 'dudoso' = no estas seguro. Se concreto y no inventes lo que no se vea ni se oiga.")
cuerpo = {"contents": [{"parts": [{"inline_data": {"mime_type": "video/mp4", "data": base64.b64encode(vid.read_bytes()).decode("ascii")}}, {"text": prompt}]}],
          "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json", **({"mediaResolution": "MEDIA_RESOLUTION_" + a.mediares.upper()} if a.mediares else {})},
          "safetySettings": [{"category": c, "threshold": "BLOCK_NONE"} for c in
                             ("HARM_CATEGORY_HARASSMENT", "HARM_CATEGORY_HATE_SPEECH", "HARM_CATEGORY_SEXUALLY_EXPLICIT", "HARM_CATEGORY_DANGEROUS_CONTENT")]}
req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{a.modelo}:generateContent?key={clave()}", data=json.dumps(cuerpo).encode("utf-8"), headers={"Content-Type": "application/json"})
try:
    r = json.loads(urllib.request.urlopen(req, timeout=600).read())
except urllib.error.HTTPError as e:
    raise SystemExit("HTTP %s: %s" % (e.code, re.sub(r"key=[A-Za-z0-9_\-]+", "key=***", e.read().decode("utf-8", "replace"))[:400]))
uso = r.get("usageMetadata", {})
c0 = (r.get("candidates") or [{}])[0]
texto = "".join(p.get("text", "") for p in c0.get("content", {}).get("parts", []))
tokens = {"entrada": uso.get("promptTokenCount"), "salida": uso.get("candidatesTokenCount"), "pensamiento": uso.get("thoughtsTokenCount")}
MAPA.mkdir(parents=True, exist_ok=True)
try:
    ficha = json.loads(texto)
    if isinstance(ficha, list):
        ficha = next((x for x in ficha if isinstance(x, dict) and x.get("escenas")), ficha[0] if ficha and isinstance(ficha[0], dict) else {})
    if not isinstance(ficha, dict) or not ficha.get("escenas"):
        raise ValueError("sin escenas")
except Exception:
    SAL.write_text(json.dumps({"modelo": a.modelo, "tokens": tokens, "sin_formato": texto[:6000]}, ensure_ascii=False, indent=1), encoding="utf-8")
    raise SystemExit(f"Gemini no devolvio JSON valido (guardado en {SAL.name}). Tokens: {tokens}")
SAL.write_text(json.dumps({"modelo": a.modelo, "fecha": time.strftime("%Y-%m-%d %H:%M"), "tokens": tokens, "ficha": ficha}, ensure_ascii=False, indent=1), encoding="utf-8")

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import escenas as ESCM  # noqa: E402
escenas, sembradas = ESCM.registrar(PROY, ficha, a.modelo, huella, time.strftime("%Y-%m-%d %H:%M"))

# arco en criterio_proyecto.md (no pisa uno existente)
crit = PROY / "_mesa_local" / "criterio_proyecto.md"
txt = crit.read_text(encoding="utf-8") if crit.is_file() else ""
if re.search(r"^#+\s*arco", txt, re.I | re.M):
    print("criterio_proyecto.md ya tiene un «Arco»: no lo piso.")
else:
    l = ["", "## Arco (Gemini, sin revisar: Claude y el director lo corrigen)", ficha.get("historia", "")]
    for e in escenas:
        d, h = e.get("desde", ""), e.get("hasta", "")
        rango = f"{d}-{h}" if h and h != d else d
        l.append(f"{rango}: [{e.get('id')} {e.get('nombre')}] {e.get('que_pasa', '')} · tono: {e.get('tono', '')}")
    crit.parent.mkdir(parents=True, exist_ok=True)
    crit.write_text(txt.rstrip() + "\n" + "\n".join(l) + "\n", encoding="utf-8")
nerr = sum(len(e.get("errores_original") or []) for e in escenas)
print(f"Listo: {len(escenas)} escenas, {nerr} errores del original marcados, {sembradas} tarjetas sembradas · tokens entrada {tokens['entrada']} salida {tokens['salida']} pensamiento {tokens['pensamiento']}")
