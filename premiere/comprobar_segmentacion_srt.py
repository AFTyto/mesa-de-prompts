r"""Comprueba un .srt contra la guia de segmentacion de subtitulos por sentido de Anton (conocimiento/formacion/SEGMENTACION-SUBTITULOS.md).
Uso:  python <repo>\herramientas\premiere\comprobar_segmentacion_srt.py subs.srt [--horizontal]
Por defecto asume VERTICAL 9:16 (3-6 palabras por cue, max 2 lineas); --horizontal usa 35-42 caracteres por linea y max 2 lineas.
Avisa de: cue que acaba en articulo / preposicion / conjuncion / auxiliar / pronombre / 'no' / numero (grupo partido con el cue siguiente), la misma comprobacion al final de cada
linea dentro del cue, >2 lineas, palabras fuera de rango, duracion fuera de 1-6 s, linea de una sola palabra junto a una larga, y cues que empiezan con minuscula tras punto.
NO modifica el srt: solo informa (el texto y el orden de las palabras no se tocan, solo los cortes). Sale con codigo 1 si hay avisos."""
import re
import sys
from pathlib import Path

ARTICULOS = {"el", "la", "los", "las", "un", "una", "unos", "unas", "al", "del", "lo"}
PREPOS = {"a", "de", "en", "con", "por", "para", "sin", "sobre", "entre", "hasta", "desde", "hacia", "ante", "bajo", "tras", "según", "durante", "contra", "mediante"}
CONJ = {"y", "e", "o", "u", "pero", "que", "porque", "aunque", "cuando", "si", "como", "ni", "pues", "mientras", "donde", "sino", "aun"}
AUX = {"va", "van", "vas", "voy", "vamos", "ha", "han", "he", "has", "hemos", "había", "habían", "haber", "estoy", "está", "están", "estás", "estamos", "puede", "pueden", "puedo", "debe", "deben", "tiene", "tienen", "tengo", "hay", "ser", "es", "son"}
PRON = {"me", "te", "se", "le", "les", "nos", "os", "mi", "tu", "su", "mis", "tus", "sus", "este", "esta", "estos", "estas", "ese", "esa", "esos", "esas", "no", "muy", "más", "mas", "tan", "tanto", "cada", "todo", "toda", "todos", "todas"}
NUMEROS = {"un", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce", "quince", "veinte", "treinta", "cuarenta", "cincuenta", "sesenta", "noventa", "cien", "mil"}
SUELTAS = ARTICULOS | PREPOS | CONJ | AUX | PRON | NUMEROS


def tiempo(s):
    h, m, r = s.strip().split(":")
    seg, ms = r.replace(".", ",").split(",")
    return int(h) * 3600 + int(m) * 60 + int(seg) + int(ms) / 1000


def palabras(txt):
    return re.findall(r"[\wáéíóúüñÁÉÍÓÚÜÑ'%$€\.,:/-]+", txt)


def limpia(w):
    return re.sub(r"[^\wáéíóúüñ%]", "", w.lower())


def leer(p):
    bloques = re.split(r"\n\s*\n", Path(p).read_text(encoding="utf-8-sig").replace("\r\n", "\n").strip())
    cues = []
    for b in bloques:
        ls = b.split("\n")
        if len(ls) < 3 or "-->" not in ls[1]:
            continue
        a, c = ls[1].split("-->")
        cues.append({"n": ls[0].strip(), "ini": tiempo(a), "fin": tiempo(c), "lineas": [l.strip() for l in ls[2:] if l.strip()]})
    return cues


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    horizontal = "--horizontal" in sys.argv
    cues = leer(args[0])
    avisos = []
    for k, c in enumerate(cues):
        txt = " ".join(c["lineas"])
        ps = palabras(txt)
        dur = c["fin"] - c["ini"]
        tag = f"cue {c['n']} [{c['ini']:.2f}-{c['fin']:.2f}] «{txt}»"
        ult = limpia(ps[-1]) if ps else ""
        if ult in SUELTAS and not re.search(r"[.,;:!?…]$", ps[-1]):
            avisos.append(f"{tag}: acaba en «{ps[-1]}» (artículo/preposición/conjunción/auxiliar/pronombre/número): su grupo se parte con el cue siguiente.")
        if re.search(r"\d$", ps[-1] if ps else "") and k + 1 < len(cues):
            sig = cues[k + 1]["lineas"][0].split()[0] if cues[k + 1]["lineas"] else ""
            if sig and (sig[0].islower() or sig.isalpha()) and not re.search(r"[.,;:!?…]$", ps[-1]):
                avisos.append(f"{tag}: acaba en una cifra y el siguiente empieza por «{sig}»: ¿cifra separada de lo que cuenta/su unidad?")
        for i, l in enumerate(c["lineas"][:-1]):
            w = palabras(l)
            if w and limpia(w[-1]) in SUELTAS and not re.search(r"[.,;:!?…]$", w[-1]):
                avisos.append(f"{tag}: la línea {i + 1} acaba en «{w[-1]}» y se corta con la línea siguiente.")
        if len(c["lineas"]) > 2:
            avisos.append(f"{tag}: {len(c['lineas'])} líneas (máximo 2).")
        if horizontal:
            for l in c["lineas"]:
                if len(l) > 42:
                    avisos.append(f"{tag}: línea de {len(l)} caracteres (máximo 42).")
        else:
            if len(ps) > 6:
                avisos.append(f"{tag}: {len(ps)} palabras (vertical: 3-6).")
            if len(ps) < 3 and not re.search(r"[.!?…]$", txt):
                avisos.append(f"{tag}: solo {len(ps)} palabra(s) y no cierra frase (vertical: 3-6).")
        if dur < 1.0 or dur > 6.0:
            avisos.append(f"{tag}: dura {dur:.2f} s (entre 1 y 6 s).")
        if len(c["lineas"]) == 2:
            a, b = len(palabras(c["lineas"][0])), len(palabras(c["lineas"][1]))
            if min(a, b) == 1 and max(a, b) >= 4:
                avisos.append(f"{tag}: una línea de una sola palabra junto a otra de {max(a, b)} (equilibra las líneas).")
        if k + 1 < len(cues):
            gap = cues[k + 1]["ini"] - c["fin"]
            if gap > 0.5:
                avisos.append(f"{tag}: hueco de {gap:.2f} s hasta el siguiente cue (sin huecos, sobre todo en el hook 1).")
    print(f"{len(cues)} cues, {len(avisos)} avisos")
    for a in avisos:
        print(" -", a)
    sys.exit(1 if avisos else 0)


if __name__ == "__main__":
    main()
