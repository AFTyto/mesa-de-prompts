"""Escribe el mejor prompt posible para Omni 1.6 usando Gemini, con el CLIP ORIGINAL delante.

Por qué existe: cuando una toma con objetos no sale (V28 T01: la mano que recibe la cápsula no es la
que la lleva a la boca), reescribir el prompt desde cero es adivinar. Gemini es el modelo de la misma
familia que Omni y ve el vídeo con su audio: puede leer CÓMO resuelve el original la acción (desde
dónde se ve, qué lo tapa, qué mano hace qué) y escribir el prompt en el formato que su propio motor
entiende. Este script no decide nada: entrega el prompt a la mesa para que el director lo apruebe.

Qué le manda, junto al clip original (con audio):
  - el fotograma inicial aprobado y los retratos del reparto (para que el prompt describa lo que de
    verdad va a entrar en el motor, y no invente ropa ni objetos)
  - las líneas exactas del guion de esa toma (mapa_guion_cortes.json), la duración real del corte y
    el acting de nuestro guion
  - el criterio de la mesa: `REGLAS_PROMPT_OMNI.md` (entero) y `_mesa_local/criterio_proyecto.md`
  - lo que ya falló en las tiradas anteriores (intentos de la tarjeta), para que no lo repita
  - si se pasa --video, lo que GENERAMOS nosotros: lo compara con el original y corrige sobre lo que
    se ve mal, no sobre una idea

Devuelve JSON con: `prompt` (el prompt final, en el formato de la mesa, en español, sin tiempos por
acción salvo que el original los necesite), ` Acting_original_leido` (cómo lo resuelve el original:
qué mano, desde dónde, qué lo tapa), `que_cambia` y `riesgos`. Escribe
`_mesa_local/prompts_g/T##.gemini.json` y lo imprime. NO toca la tarjeta salvo con --aplica.

Uso (desde trabajo/videos/<Vxx>/, p. ej. trabajo/videos/cayenne/V28/):
    python <repo>/herramientas/omni/prompt_omni_gemini.py T01
    python .../prompt_omni_gemini.py T01 --video TAKES/T01_v4.mp4      # con nuestro último intento
    python .../prompt_omni_gemini.py T01 --aplica                       # escribe el prompt en la tarjeta
    python .../prompt_omni_gemini.py T01 --forzar [--modelo gemini-3.5-flash] [--seco]
Modelo: --modelo o MESA_VISOR_MODELO (default gemini-3.5-flash). GEMINI_API_KEY del .env: nunca se imprime.
Coste: tokens de entrada y salida por toma (un clip de 5 s con audio son unos miles). Se imprimen.
"""
import argparse
import base64
import json
import os
import pathlib
import re
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[2]

ap = argparse.ArgumentParser()
ap.add_argument("toma", help="número de toma, T01")
ap.add_argument("--mesa", default="_mesa_local")
ap.add_argument("--clip", help="clip original (default CLIPS/orig/T##.mp4)")
ap.add_argument("--video", help="nuestra última tirada, para que la compare con el original")
ap.add_argument("--imagenes", nargs="*", help="imágenes de referencia (default: el frame y los retratos de la tarjeta)")
ap.add_argument("--modelo", default=os.environ.get("MESA_VISOR_MODELO", "gemini-3.5-flash"))
ap.add_argument("--forzar", action="store_true", help="rehazlo aunque ya exista el fichero")
ap.add_argument("--aplica", action="store_true", help="escribe el prompt en la tarjeta y en su spec")
ap.add_argument("--seco", action="store_true", help="no incluye las reglas de la mesa (más barato, peor criterio)")
ap.add_argument("--brief", help="lo que quiere el director, texto literal, en español (prioridad máxima)")
ap.add_argument("--con-prompts", type=int, default=2, dest="con_prompts",
                help="incluye los N últimos prompts usados (con su diagnóstico), para que MEJORE lo que ve en vez de "
                     "escribir otro desde cero. 0 = no los manda")
ap.add_argument("--duracion", type=float, help="segundos que se le piden al motor (default: los de la tarjeta)")
ap.add_argument("--etiqueta", default="", help="sufijo del fichero de salida (p. ej. v5) para conservar varias pasadas")
a = ap.parse_args()

T = a.toma
PROY = pathlib.Path(".")
MESA = pathlib.Path(a.mesa)
OUT = MESA / "prompts_g"
CLIP = pathlib.Path(a.clip) if a.clip else PROY / "CLIPS" / "orig" / ("%s.mp4" % T)
if not CLIP.is_file():
    sys.exit("no existe el clip original %s" % CLIP)

card_p = MESA / "items" / ("V_%s.json" % T)
card = json.loads(card_p.read_text(encoding="utf-8")) if card_p.is_file() else {}
if isinstance(card.get("data"), dict):
    card = card["data"]

mapa_p = PROY / "mapa_guion_cortes.json"
mapa = json.loads(mapa_p.read_text(encoding="utf-8")) if mapa_p.is_file() else []
if isinstance(mapa, dict):
    mapa = mapa.get("frases") or mapa.get("cortes") or []
corte = next((c for c in mapa if str(c.get("corte")) == T or str(c.get("toma")) == T), None)
if not corte:
    sys.exit("mapa_guion_cortes.json no tiene el corte %s" % T)
LINEAS = [ln for f in (corte.get("frases") or []) for ln in (f.get("nuestro") or [])]
if not LINEAS:
    sys.exit("el corte %s no tiene líneas en el mapa" % T)
corte_dur = round(corte.get("dur") or (corte.get("fin", 0) - corte.get("ini", 0)), 2)
card_dur = float(card.get("duracion") or 0)
duracion = a.duracion or (card_dur if card_dur >= corte_dur else corte_dur)
if duracion > corte_dur:
    print("AVISO: se le piden %s s al motor cuando el corte real es %s s (%s): lo que sobra se recorta en montaje. "
          "Se hace así cuando la toma necesita aire para caber con todas sus acciones." % (duracion, corte_dur, T))
act = dict(corte.get("acting_nuestro") or {})
act.pop("batidas_mapeadas_sobre_los_tiempos_reales", None)   # llevan tiempos y la cuchara: las escribe el director
ACTING = json.dumps(act, ensure_ascii=False, indent=1)
VOZ = ", ".join(sorted({p.get("nombre", "") for p in (corte.get("personas") or []) if p.get("nombre")})) or "el personaje que habla"


def b64(p):
    return base64.b64encode(pathlib.Path(p).read_bytes()).decode()


def part_text(s):
    return {"text": s}


def part_video(p):
    return {"inline_data": {"mime_type": "video/mp4", "data": b64(p)}}


def part_image(p):
    ext = pathlib.Path(p).suffix.lower().lstrip(".")
    ext = "jpeg" if ext in ("jpg", "jpeg") else ext
    return {"inline_data": {"mime_type": "image/" + ext, "data": b64(p)}}


IMGS = a.imagenes
if not IMGS:
    IMGS = []
    for r in card.get("refs") or []:
        p = r.get("path") if isinstance(r, dict) else (r[0] if isinstance(r, (list, tuple)) else r)
        if p and pathlib.Path(p).is_file():
            IMGS.append(p)
    if not IMGS:
        for pat in ("TOMAS/PRODUCTO/%s_producto_v1.png", "TOMAS/SWAP/%s_swap_v1.png"):
            p = pat % T
            if pathlib.Path(p).is_file():
                IMGS.append(p)
                break

REGLAS = ""
if not a.seco:
    for p in (REPO / "artefactos" / "mesa_de_prompts" / "REGLAS_PROMPT_OMNI.md",
              pathlib.Path(a.mesa) / "criterio_proyecto.md"):
        if p.is_file():
            REGLAS += "\n\n=== %s ===\n" % p.name + p.read_text(encoding="utf-8")

intentos = []
for r in card.get("resultados") or []:
    d = r.get("diagnostico") or {}
    linea = "v%s (estado: %s)" % (r.get("v"), r.get("estado"))
    if d:
        linea += ": fallo=%s | lo que cambié: %s" % (d.get("fallo"), d.get("cambio", ""))
        if d.get("leccion"):
            linea += " | lo que aprendí: %s" % d["leccion"]
    prompt_prev = r.get("prompt") or ""
    if a.con_prompts and prompt_prev:
        linea += "\n   PROMPT QUE SE USÓ EN ESA TIRADA:\n%s" % prompt_prev
    intentos.append(linea)
intentos = intentos[-a.con_prompts:] if a.con_prompts else intentos

video_part = ""
if a.video:
    video_part = ("\nY ADEMÁS te mando %s: es lo que NOSOTROS ya generamos con un prompt anterior para esta misma "
                  "toma. Compáralo plano a plano con el original y escribe el prompt nuevo corrigiendo lo que en "
                  "nuestro clip se ve mal, sin tocar lo que ya se ve bien.\n" % a.video)

BRIEF = ""
if a.brief:
    BRIEF = ("\n\nLO QUE PIDE EL DIRECTOR (esto manda por encima de todo lo demás, escríbelo tal cual en el "
             "prompt, sin reinterpretarlo):\n%s\n" % a.brief)

PEDIDO = """Te mando, en este orden: __ORDEN__

Escribe el MEJOR PROMPT POSIBLE para que Omni 1.6 (Veo de Google, el motor que va a generar el clip) saque esta
toma a la primera. Eres el modelo de su misma familia: usa cómo entiende ese motor los prompts, y sobre todo
copia cómo resuelve EL ORIGINAL la acción (desde qué lado del plano se ve, qué lo tapa, qué mano hace qué,
cuántas batidas caben en la duración): eso vale más que añadir adjetivos.

Condiciones innegociables:
1. Duración exacta __DUR__ s, UNA sola toma continua, vertical 9:16, sin cortes.
2. Las palabras son estas y solo estas, dichas por __VOZ__: __LINEAS__
   No cambies ni una palabra, no añadas ninguna, no acortes.

3. El prompt arranca describiendo el fotograma inicial aprobado (la imagen de referencia): el motor tiene que
   arrancar idéntico a esa imagen. NO nombres ningún objeto que no esté en ella.
4. Sin tiempos por acción: las acciones van en un bloque «Coreografía:» en orden, una por línea, encadenadas y
   en paralelo cuando el original las hace a la vez. Nada de «a los 2,5 segundos».
5. La acción con el objeto se escribe en micropasos de contacto, con la mirada, y DICIENDO QUÉ MANO hace cada
   cosa y desde qué lado del plano: si el original tapa el instante del contacto con el cuerpo de alguien,
   pídele exactamente ese recurso (oclusión) en lugar de pedirle que muestre el contacto.
6. Un objeto, una vez: no desaparece, no flota, no se duplica, no cambia de color. Y di DÓNDE está cada objeto.
7. Sin subtítulos, sin texto en pantalla, sin marcas de agua, sin música. Imagen limpia, sin letras ni rótulos.
8. Acting humano, sin sobreactuación: nadie actúa como si estuviera en un anuncio.
9. El acting que hay que conseguir es este (lo decidió el director; tradúcelo a coreografía, no lo copies tal cual):
__ACTING__
10. Formato: el de las reglas de la mesa (un párrafo de arranque y después bloques Personajes / Lugar /
   Objetos / Coreografía / Cámara / Emoción / Voces / Sonido), en español de España, sin markdown.__VIDEO__

Devuelve SOLO JSON:
{"prompt": "<el prompt completo, listo para pegar>",
 "acting_original_leido": "<cómo el ORIGINAL resuelve la acción, en 3-6 líneas: qué mano, desde dónde entra,
   qué se ve y qué no se ve, en qué momento>",
 "nuestro_error": "<si te mando nuestro clip: qué se ve mal en él, concretado; si no, vacío>",
 "que_cambia": "<qué has cambiado respecto a un prompt con acciones medidas, y por qué va a funcionar>",
 "riesgos": ["<lo que puede fallar y con qué>"],
 "actuar_o_omitir": ["<lo que es mejor NO pedirle y resolverlo en montaje o con el frame>"]}__BRIEF____INTENTOS__"""

_base = ("1) el clip ORIGINAL de la competencia (con su audio), 2) %d imágenes nuestras (el fotograma inicial "
         "aprobado y los retratos del reparto)" % len(IMGS))
ORDEN = _base + (", 3) nuestro clip generado." if a.video else ".")
PEDIDO = (PEDIDO.replace("__ORDEN__", ORDEN).replace("__DUR__", str(duracion))
          .replace("__VOZ__", VOZ).replace("__LINEAS__", json.dumps(LINEAS, ensure_ascii=False))
          .replace("__ACTING__", ACTING).replace("__VIDEO__", video_part).replace("__BRIEF__", BRIEF)
          .replace("__INTENTOS__",
                   ("\n\nLo que ya falló en nuestros intentos anteriores (no lo repitas tal cual):\n"
                    + "\n".join(intentos)) if intentos else ""))

parts = [part_video(CLIP)]
for p in IMGS:
    parts.append(part_image(p))
if a.video:
    parts.append(part_video(pathlib.Path(a.video)))
parts.append(part_text(PEDIDO + (("\n\n=== CRITERIO DE LA MESA (aplícalo) ===\n%s" % REGLAS) if REGLAS else "")))

url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % a.modelo
out = OUT / ("%s.gemini%s.json" % (T, ("_" + a.etiqueta.strip("_")) if a.etiqueta else ""))
if out.is_file() and not a.forzar:
    sys.exit("ya existe %s (usa --forzar)" % out)


def clave():
    for env in (REPO / ".env",):
        if env.is_file():
            for ln in env.read_text(encoding="utf-8").splitlines():
                if ln.strip().startswith("GEMINI_API_KEY="):
                    return ln.split("=", 1)[1].strip()
    k = os.environ.get("GEMINI_API_KEY")
    if not k:
        sys.exit("falta GEMINI_API_KEY en el .env del repo")
    return k


import urllib.request

cuerpo = {"contents": [{"parts": parts}],
          "generationConfig": {"temperature": 0.3, "responseMimeType": "application/json"},
          "safetySettings": [{"category": c, "threshold": "BLOCK_LOW_AND_ABOVE"}
                             for c in ("HARM_CATEGORY_HARASSMENT", "HARM_CATEGORY_HATE_SPEECH",
                                       "HARM_CATEGORY_SEXUALLY_EXPLICIT", "HARM_CATEGORY_DANGEROUS_CONTENT")]}
req = urllib.request.Request("%s?key=%s" % (url, clave()), data=json.dumps(cuerpo).encode("utf-8"),
                            headers={"Content-Type": "application/json"}, method="POST")
t0 = time.time()
try:
    r = json.load(urllib.request.urlopen(req, timeout=300))
except urllib.error.HTTPError as e:
    sys.exit("Gemini %s: %s" % (e.code, e.read().decode("utf-8")[:400]))
uso = r.get("usageMetadata", {})
txt = "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
try:
    res = json.loads(txt)
except Exception:
    res = {"prompt": txt, "raw": True}

res["toma"] = T
res["modelo"] = a.modelo
res["fecha"] = time.strftime("%Y-%m-%d %H:%M")
res["clip"] = str(CLIP)
res["imagenes"] = IMGS
res["nuestro_video"] = a.video or ""
res["tokens"] = {"entrada": uso.get("promptTokenCount"), "salida": uso.get("candidatesTokenCount"),
                 "pensamiento": uso.get("thoughtsTokenCount")}
res["segundos_llamada"] = round(time.time() - t0, 1)
OUT.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

print("%s | modelo %s | tokens entrada %s salida %s pensamiento %s | %s s -> %s"
      % (T, a.modelo, res["tokens"]["entrada"], res["tokens"]["salida"], res["tokens"]["pensamiento"],
         res["segundos_llamada"], out))
print("\n--- ACTING DEL ORIGINAL (leído por Gemini) ---")
print(res.get("acting_original_leido", "(no lo dijo)"))
if res.get("nuestro_error"):
    print("\n--- QUÉ ESTÁ MAL EN NUESTRO CLIP ---")
    print(res["nuestro_error"])
print("\n--- PROMPT PROPUESTO (%d caracteres) ---" % len(res.get("prompt", "")))
print(res.get("prompt", ""))
print("\n--- QUÉ CAMBIA Y POR QUÉ ---")
print(res.get("que_cambia", ""))
print("\n--- RIESGOS ---")
print("\n".join("- " + x for x in (res.get("riesgos") or [])))
if res.get("actuar_o_omitir"):
    print("\n--- MEJOR NO PEDIRLE (resolverlo en montaje o con el frame) ---")
    print("\n".join("- " + x for x in res["actuar_o_omitir"]))

if a.aplica:
    prompt = res.get("prompt", "")
    mal = []
    for ln in LINEAS:
        if ln not in prompt:
            mal.append("no está la frase exacta: %s" % ln)
    if re.search(r"cuchara|cubierto", prompt, re.I):
        mal.append("nombra un cubierto (no está en el frame aprobado)")
    if re.search(r"\d,\d+\s+s\b", prompt):
        mal.append("tiempos por acción")
    if mal:
        sys.exit("\nNO lo aplico a la tarjeta: %s\n(aplícalo a mano o vuelve a pedirlo con --brief)" % " | ".join(mal))
    for f in (card_p, pathlib.Path(a.mesa) / "seed_video" / ("%s.json" % T)):
        if not f.is_file():
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        d["prompt_es"] = prompt
        d["prompt_de"] = "gemini (%s), con el clip original delante" % a.modelo
        d["upd"] = int(time.time() * 1000)
        f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        print("aplicado a %s" % f)
