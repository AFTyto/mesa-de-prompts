r"""Mesa de prompts - SEGUNDO VISOR IA de una toma: manda el corte original (con audio) a un modelo de Google (API de Google AI Studio) y guarda su ficha.

Por que existe: el mapa de acciones (un fotograma cada 0,5 s) no basta para entender tomas dificiles (que un beso es insistente y no tierno, que un "estoy cansada" es un
rechazo). Un modelo que ve el VIDEO con su audio aporta una segunda lectura independiente, que se compara con la de Claude y con el ojo del director.

Cada toma se analiza en DOS pasadas, con el mismo esquema de ficha:
  1) CIEGA: el clip solo (sin guion ni historia). Dice que ve y que oye.
  2) CON CONTEXTO: el clip + la historia del proyecto (criterio_proyecto.md) + los dialogos del original y del guion nuestro + lo que pasa en la toma anterior y la siguiente.
     Dice que significa: intencion, subtexto, y marca donde la lectura con contexto cambia lo que vio a ciegas.
Si las dos difieren, el contexto esta sesgando o la toma es ambigua: eso se le pregunta al director.

Uso (desde trabajo/videos/<Vxx>/, con CLIPS/orig/T##.mp4, mapa_guion_cortes.json y, si existe, _mesa_local/criterio_proyecto.md):
    python <repo>\herramientas\artefactos\mesa_de_prompts\visor_gemini.py T01 T02 T03 [--modelo gemini-3.5-flash] [--forzar] [--solo ciega|contexto]
Salida: CLIPS/mapa/T##.visor_gemini.json  (ambas pasadas, modelo, tokens usados). No toca la mesa ni genera nada de pago de video.
Modelo: --modelo o variable MESA_VISOR_MODELO (por defecto gemini-3.5-flash). La clave GEMINI_API_KEY se lee de .env del repo; nunca se imprime.
Coste: se imprimen los tokens de cada llamada; el precio depende del modelo (ver la pagina de precios de AI Studio). Un clip de 6-15 s son unos miles de tokens.
Seguridad de contenido: se piden los umbrales mas laxos para poder analizar escenas de pareja; si el modelo aun asi bloquea, la ficha de esa pasada queda como
{"bloqueada": "..."} y esa toma se queda solo con la lectura de Claude y la del director.
"""
if __name__ == "__main__":
    try:
        import uso_log
        uso_log.script(__file__)
    except Exception:
        pass
import argparse
import base64
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("tomas", nargs="+", help="T01 T02 ...")
ap.add_argument("--modelo", default=os.environ.get("MESA_VISOR_MODELO", "gemini-3.5-flash"))
ap.add_argument("--forzar", action="store_true", help="repite aunque ya exista la ficha")
ap.add_argument("--solo", choices=["ciega", "contexto"], help="solo una de las dos pasadas")
ap.add_argument("--pregunta", help="pregunta libre sobre el clip (p. ej. el recorrido de la camara); guarda CLIPS/mapa/T##.pregunta.json y no hace las dos pasadas")
a = ap.parse_args()

PROY = pathlib.Path(".").resolve()
raiz = next(p for p in [PROY, *PROY.parents] if (p / ".env").exists())


def clave():
    k = os.environ.get("GEMINI_API_KEY")
    if k:
        return k
    for l in (raiz / ".env").read_text(encoding="utf-8").splitlines():
        if l.startswith("GEMINI_API_KEY="):
            return l.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("falta GEMINI_API_KEY en .env")


ESQUEMA = """Devuelve SOLO un JSON con exactamente estos campos (en espanol):
{
 "resumen": "2-3 frases: que pasa en la toma, de principio a fin",
 "por_segundo": [ {"t": "0-2", "quien": "personaje", "accion": "accion fisica concreta y observable"} ],
 "contacto_fisico": "quien toca a quien, donde y como (intensidad, ritmo, zona del cuerpo), o 'ninguno'",
 "miradas": "hacia donde mira cada persona en cada tramo; si alguien mira a camara, di cuando",
 "manos_objetos": "que tiene cada mano y que objetos se mueven o cambian de dueno",
 "camara": "tipo de plano y movimiento de camara",
 "audio": "quien habla y que se oye (en el idioma original); palabras exactas si las distingues; sonidos; musica",
 "emocion": "emocion de cada personaje, con las senales observables (ojos, cejas, boca, postura)",
 "subtexto": "que quiere cada personaje y que hay entre lineas",
 "dudas": ["lo que no se distingue o es ambiguo"]
}
Se concreto y comprobable. No inventes nada que no se vea u oiga: si dudas, ponlo en "dudas"."""


def prompt_ciega():
    return ("Eres un analista de cine publicitario. Mira este corte de un anuncio (con su audio) y describe con precision lo que ves y oyes. "
            "No sabes nada de la historia: describe solo lo observable y lo que se desprende del propio clip.\n\n" + ESQUEMA)


def contexto_proyecto():
    p = PROY / "_mesa_local" / "criterio_proyecto.md"
    return p.read_text(encoding="utf-8") if p.is_file() else "(sin ficha de criterio del proyecto)"


def vecinos(t):
    n = int(t[1:])
    m = {c["corte"]: c for c in json.loads((PROY / "mapa_guion_cortes.json").read_text(encoding="utf-8"))}

    def lineas(k):
        c = m.get(f"T{k:02d}")
        if not c or not c["frases"]:
            return "(sin dialogo)"
        return " | ".join(f"{f['original']} -> {' / '.join(f['nuestro'])}" for f in c["frases"])
    return n, m, lineas


def prompt_contexto(t):
    n, m, lineas = vecinos(t)
    return ("Eres un analista de cine publicitario y vas a interpretar un corte de un anuncio drama dentro de su historia.\n\n"
            "HISTORIA Y LECTURA POR ESCENA DEL PROYECTO (borrador del director):\n" + contexto_proyecto() + "\n\n"
            f"TOMA {t}. Dialogo del original (ingles) -> nuestro guion (espanol), en esta toma:\n{lineas(n)}\n\n"
            f"Toma anterior ({n-1:02d}): {lineas(n-1) if n > 1 else '(es la primera)'}\nToma siguiente ({n+1:02d}): {lineas(n+1) if (n+1) <= len(m) else '(es la ultima)'}\n\n"
            "Mira el clip adjunto (con su audio) y haz la ficha. Interpreta intenciones y subtexto usando la historia, pero describe con honestidad lo que SE VE: "
            "si lo que ves contradice la lectura del director, dilo en 'dudas'. Anade el campo \"contexto_cambia\": lo que, gracias al contexto, "
            "entiendes distinto de lo que se ve a simple vista.\n\n" + ESQUEMA)


def llamar(prompt, video_b64):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{a.modelo}:generateContent?key={clave()}"
    cuerpo = {"contents": [{"parts": [{"inline_data": {"mime_type": "video/mp4", "data": video_b64}}, {"text": prompt}]}],
              "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
              "safetySettings": [{"category": c, "threshold": "BLOCK_NONE"} for c in
                                 ("HARM_CATEGORY_HARASSMENT", "HARM_CATEGORY_HATE_SPEECH", "HARM_CATEGORY_SEXUALLY_EXPLICIT", "HARM_CATEGORY_DANGEROUS_CONTENT")]}
    req = urllib.request.Request(url, data=json.dumps(cuerpo).encode("utf-8"), headers={"Content-Type": "application/json"})
    try:
        r = json.loads(urllib.request.urlopen(req, timeout=300).read())
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        txt = re.sub(r"key=[A-Za-z0-9_\-]+", "key=***", txt)[:400]
        return {"bloqueada": f"HTTP {e.code}: {txt}"}, {}
    uso = r.get("usageMetadata", {})
    c = (r.get("candidates") or [{}])[0]
    if c.get("finishReason") not in (None, "STOP") and not c.get("content"):
        return {"bloqueada": f"finishReason={c.get('finishReason')}; promptFeedback={r.get('promptFeedback')}"}, uso
    texto = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []))
    try:
        return json.loads(texto), uso
    except Exception:
        return {"sin_formato": texto[:3000]}, uso


for t in a.tomas:
    clip = PROY / "CLIPS" / "orig" / f"{t}.mp4"
    salida = PROY / "CLIPS" / "mapa" / f"{t}.visor_gemini.json"
    if not clip.is_file():
        print(t, "no existe", clip)
        continue
    if salida.is_file() and not a.forzar:
        print(t, "ya tiene ficha (usa --forzar)")
        continue
    b64 = base64.b64encode(clip.read_bytes()).decode("ascii")
    if a.pregunta:
        ficha, uso = llamar("Mira este corte de un anuncio (con su audio) y responde con precision, en espanol, solo a lo que se pregunta, segundo a segundo cuando proceda y sin inventar.\n\nPREGUNTA: " + a.pregunta + "\n\nDevuelve un JSON {\"respuesta\": \"...\", \"por_segundo\": [{\"t\": \"0-2\", \"detalle\": \"...\"}], \"dudas\": [\"...\"]}", b64)
        (PROY / "CLIPS" / "mapa" / f"{t}.pregunta.json").write_text(json.dumps({"toma": t, "modelo": a.modelo, "pregunta": a.pregunta, "respuesta": ficha, "tokens": {"entrada": uso.get("promptTokenCount"), "salida": uso.get("candidatesTokenCount"), "pensamiento": uso.get("thoughtsTokenCount")}}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"[{t}] pregunta: tokens entrada {uso.get('promptTokenCount')} salida {uso.get('candidatesTokenCount')} pensamiento {uso.get('thoughtsTokenCount')}", flush=True)
        continue
    res = {"toma": t, "modelo": a.modelo, "fecha": time.strftime("%Y-%m-%d %H:%M"), "clip_bytes": clip.stat().st_size}
    for nombre, mk in (("ciega", prompt_ciega), ("contexto", lambda: prompt_contexto(t))):
        if a.solo and a.solo != nombre:
            continue
        ficha, uso = llamar(mk(), b64)
        res[nombre] = ficha
        res[f"tokens_{nombre}"] = {"entrada": uso.get("promptTokenCount"), "salida": uso.get("candidatesTokenCount"), "pensamiento": uso.get("thoughtsTokenCount")}
        print(f"[{t}] pasada {nombre}: {'BLOQUEADA' if 'bloqueada' in ficha else 'ok'} · tokens {res[f'tokens_{nombre}']}", flush=True)
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
