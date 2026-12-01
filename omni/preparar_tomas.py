"""Prepara los prompts de las tomas de Omni (drama-ad-machine + ESTRATEGIA VALIDADA de Lino del 14 nov, V462/FLOW/_ESPEC_estrategia.md) de TODOS los planos de un clon IA Drama.
uso (desde la raiz del repo): python preparar_tomas.py V561 [primero=1] [ultimo=999]
  Lee MAPA_FINAL/MAPA_FINAL_<V>.json (imagen final = primer fotograma). Un modelo de Gemini que VE la imagen escribe en ingles personajes (edad, pelo, ropa), anclas y guion de eventos
  (sin nombres, sin palabras que la politica rechaza, linea de CONTEXTO benigna antes de cada frase citada, sin gestos atados a palabras) y se ensambla el prompt con
  Duration / Single continuous shot / References / Characters / Place and anchors / Props / Event script / Emotion / Voices / Sound / Consistency.
  Salida: trabajo/videos/<V>/TOMAS/jobs_<plano>.json, prompts/<plano>.txt y <plano>.expect.txt (frases habladas para qc.py). Cache en TOMAS/_texto.json (borrar para rehacer)."""
import base64, io, json, re, sys, time, urllib.request
from pathlib import Path
from PIL import Image

V = sys.argv[1]
a = int(sys.argv[2]) if len(sys.argv) > 2 else 1
b = int(sys.argv[3]) if len(sys.argv) > 3 else 999
R = Path("trabajo/videos") / V
T = R / "TOMAS"
(T / "prompts").mkdir(parents=True, exist_ok=True)
KEY = [l.split("=", 1)[1].strip() for l in open(".env", encoding="utf-8") if l.startswith("GEMINI_API_KEY=")][0]
MODEL = "gemini-3.5-flash"
ACENTO = "speaking Spanish with a soft Latin American accent."
VOZ = {  # frase fija por personaje, se pega igual en todas sus tomas
    "MARI": "The woman has a warm, low, slightly tired voice, a woman in her late forties " + ACENTO,
    "RAFA": "The man has a warm, friendly baritone voice, a man in his late forties " + ACENTO,
    "MONICA": "The woman in the camel coat has a light, quick, polite voice, a woman in her forties " + ACENTO,
    "LETY": "The woman in the green top has a bright, firm, energetic voice, a woman in her late forties " + ACENTO,
    "XIMENA": "The young woman has a lively, slightly teasing voice, a woman of twenty " + ACENTO,
    "ROSY": "The woman with glasses has a brisk, slightly raspy voice, a woman in her fifties " + ACENTO,
    "FOTOGRAFO": "The man has a cheerful, resonant voice, a man in his late fifties " + ACENTO,
    "COMPANERA": "The woman has a smooth, calm voice, a woman in her late forties " + ACENTO,
}
ESCENARIO_EN = {
    "SUPER": "a supermarket produce aisle", "ESTACIONAMIENTO": "a supermarket parking lot", "INTERIOR DEL COCHE": "the inside of a car", "COMEDOR DE LA CASA": "a family dining room",
    "RECAMARA": "a bedroom", "COCINA DE MARI": "a home kitchen at night with a round table", "JARDIN": "the front garden and entrance of a house in daylight",
    "COMEDOR": "a home dining room and kitchen in the morning", "HOSPITAL": "a hospital nursing office", "SALON DE BAILE": "a ballroom at a reunion party", "COCINA DE DIA": "a home kitchen in daylight",
}
PROHIBIDAS = "shove, throw, thrown, force, violent, contempt, disdain, humiliation, hurt, cold, stern, frightened, elderly, bloated, pregnant, Mexican, fat, crying hard, sobbing, tears streaming, weight, body"


def imagen_b64(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((720, 1280))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode()


def llm(p, hablado, en_off):
    spoken = hablado if hablado else "NONE (no spoken line in this take)"
    escenario = next((v for k, v in ESCENARIO_EN.items() if p["escenario"].upper().startswith(k)), "the room in the first frame")
    producto = "pouch" in (p["accion"] or "").lower() or "paquete" in (p["accion"] or "").lower() or "paquete" in (p["camara"] or "").lower()
    prompt = (
        "You write ONE shot of a video-generation prompt for a drama ad. The attached image is the exact first frame of the shot. Write in plain English.\n"
        "RULES. Never use character names (the quoted Spanish lines are the only place a name may appear); refer to people by what they look like in the image (hair, clothing). "
        f"Never use these words: {PROHIBIDAS}. Describe emotion with small physical cues (eyebrows lift, lips part, eyes lower, gentle smile); keep everything calm and realistic, no big laughs, no cartoon emotion. "
        "No gestures tied to a word of the dialogue. No em dashes, no ellipses, no curly quotes. Use 'a slight nod' type small general gestures only.\n"
        f"Setting: {escenario} (use only this setting; never invent another room). Shot data (Spanish source): duration {p['toma_omni_s']} s; camera: {p['camara']}; action: {p['accion']}; "
        f"people: {p['personajes']}; who speaks: {p['quien_habla']}; voice-over only (nobody speaks on screen): {en_off}.\n"
        f"Spoken lines (Spanish, copy each line EXACTLY, same accents and punctuation, inside double quotes): {spoken}\n"
        + ("The product pouch appears in this shot: call it 'the pouch', never describe its contents, never mention text, logos or brand names on it, say it keeps its size and stays still. " if producto else "")
        + 'Return JSON with keys: "camera" (one sentence: locked-off or the slow move matching the source camera, no cuts), '
        '"characters" (one sentence per person visible: apparent age, hair, face shape in plain words and clothing exactly as in the image), '
        '"place" (each person anchored to a stable object visible in the image, and nobody else enters the frame), '
        '"props" (objects handled and whose hand holds them at the start; none if there are none), '
        f'"events" (the event script: segments covering exactly 0 to {p["toma_omni_s"]} seconds, one per line, format "0-2 seconds: ... At the end, <observable state>."; '
        'a spoken segment is: <short previous action if any>, <CONTEXT: one clause of 8 to 15 words in English naming the benign topic of the line without copying it, e.g. "greets someone beside her warmly">, '
        'and says calmly, in Spanish: "<exact line>" with small lip movements. She/He finishes the last word by X seconds. At the end, <observable state>; '
        'with two speakers put a context clause before each line and say who speaks in each segment; the person who is not speaking keeps the mouth naturally closed), '
        '"emotion" (one sentence), "sound" (room tone and any simple sound effect in plain words), '
        '"gaze" (one short phrase for the consistency line, e.g. "eyes slightly to the left of the camera, at the man, never into the lens", unless the first frame already looks at the lens).'
    )
    body = {"contents": [{"parts": [{"inline_data": {"mime_type": "image/jpeg", "data": imagen_b64(p["imagen_final"])}}, {"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.3}}
    err = None
    for _ in range(3):
        try:
            r = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={KEY}",
                data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            o = json.loads(urllib.request.urlopen(r, timeout=180).read())
            return json.loads(o["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as e:  # noqa
            err = e
            time.sleep(3)
    raise err


def quien(txt):
    t = txt.upper()
    out = []
    for k, pat in [("MARI", "MARI"), ("RAFA", "RAFA"), ("MONICA", "M[OÓ]NICA"), ("LETY", "LETY"), ("XIMENA", "XIMENA"), ("ROSY", "ROSY"),
                   ("FOTOGRAFO", "FOT[OÓ]GRAFO"), ("COMPANERA", "COMPA[ÑN]ERA")]:
        if re.search(pat, t):
            out.append(k)
    return out


ETIQ = r"[A-ZÁÉÍÓÚÑ ]{3,}(\([^)]*\))?:\s*"


def limpia(s):
    # etiquetas de hablante dentro de las comillas ("RAFA: ¿Qué?" -> "¿Qué?"), marcas de edicion, corchetes y nombres propios fuera de las comillas
    s = re.sub(r'"\s*' + ETIQ, '"', s)
    s = re.sub(r'"\(continuaci[oó]n\)\s*', '"', s)
    s = re.sub(r"<([^>]*)>", r"\1", s)
    partes = re.split(r'("[^"]*")', s)
    partes = [x if x.startswith('"') else re.sub(r"\b(Mari|Rafa|M[oó]nica|Lety|Ximena|Rosy)\b", "her friend", x) for x in partes]
    s = "".join(partes)
    s = re.sub(r"\bCONTEXT:\s*", "", s)
    s = re.sub(r"\b(looks|looking|gazes|gazing|directed|eyes)( straight| forward| directly)? (at|toward|towards|into) the (camera lens|lens|camera)\b", lambda m: ("eyes slightly" if m.group(1) == "eyes" else m.group(1) + " slightly") + " to the side of the camera, never into the lens", s)
    s = s.replace("—", "-").replace("–", "-").replace("…", "...").replace("“", '"').replace("”", '"').replace("’", "'")
    return s


cache = json.load(open(T / "_texto.json", encoding="utf-8")) if (T / "_texto.json").exists() else {}
for p in json.load(open(R / "MAPA_FINAL" / f"MAPA_FINAL_{V}.json", encoding="utf-8")):
    i = p["plano"]
    num = int(re.match(r"\d+", i[1:]).group(0))
    if not (a <= num <= b):
        continue
    linea = p.get("linea")
    en_off = "en off" in str(p.get("quien_habla", "")).lower() or "(voz en off)" in str(linea or "").lower()
    hablado = None if (en_off or not linea) else linea
    if i not in cache:
        cache[i] = llm(p, hablado, en_off)
        json.dump(cache, open(T / "_texto.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    c = {k: limpia(chr(10).join(map(str, v)) if isinstance(v, list) else str(v)) for k, v in cache[i].items()}
    dur = int(p["toma_omni_s"])
    voces = [VOZ[k] for k in quien(p["quien_habla"]) if k in VOZ] if hablado else []
    if voces:
        voces_t = " ".join(voces) + (" This is the only speaker." if len(voces) == 1 else " They speak in turn, one at a time.")
    else:
        voces_t = "Nobody speaks."
    prompt = (
        f"Duration: {dur} seconds.\nSingle continuous shot, {c['camera'][0].lower() + c['camera'][1:]} No cuts.\n\n"
        "References: the attached image is the exact first frame. Keep its framing, lighting, colors and the look of every person and object exactly as shown.\n\n"
        f"Characters: {c['characters']} Each keeps this appearance, clothing, hair and voice throughout.\n\n"
        f"Place and anchors: {c['place']}\n\nProps: {c['props']}\n\nEvent script:\n{c['events']}\n\nEmotion: {c['emotion']}\n\nVoices: {voces_t}\n\n"
        f"Sound: {c['sound']} No music. No subtitles, no on-screen text.\n\n"
        f"Consistency: {c['gaze'].rstrip('. ')}. Faces, clothing and the room stay exactly as in the first frame."
    )
    (T / "prompts" / f"{i}.txt").write_text(prompt, encoding="utf-8")
    spoken = re.findall(r'"([^"]+)"', c["events"])
    (T / f"{i}.expect.txt").write_text("\n".join(spoken), encoding="utf-8")
    job = dict(key=i, kind="video", out=f"trabajo/videos/{V}/TOMAS/{i}.mp4", prompt=prompt, refs=[p["imagen_final"]],
               aspect_ratio="9:16", resolution="720p", duration=dur)
    json.dump({"jobs": [job]}, open(T / f"jobs_{i}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(i, dur, "s", "hablado" if hablado else "sin habla", flush=True)
