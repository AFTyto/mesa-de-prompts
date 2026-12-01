"""Vuelca una transcripcion exportada de Premiere (JSON con segments/words) a un txt legible: un segmento por linea con inicio, fin, hablante y texto.
uso (desde la raiz del repo): python herramientas/premiere/volcar_transcripcion.py <entrada.json> <salida.txt>
Formato de salida: n | inicio-fin (s, de la secuencia) | hablante (4 ultimos caracteres) | n palabras | texto. Tambien marca con '!' los segmentos que se solapan con el anterior."""
import json
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
d = json.loads(src.read_text(encoding="utf-8-sig"))
lin = []
prev_fin = -1
for i, s in enumerate(d["segments"]):
    ws = [w for w in s.get("words", []) if w.get("type") == "word"]
    if not ws:
        continue
    ini = ws[0]["start"]
    fin = ws[-1]["start"] + ws[-1]["duration"]
    marca = "!" if ini < prev_fin - 0.05 else " "
    lin.append(f"{i:3d}{marca}| {ini:7.2f}-{fin:7.2f} | {s.get('speaker', '')[-4:]} | {len(ws):2d} | {' '.join(w['text'] for w in ws)}")
    prev_fin = max(prev_fin, fin)
out.write_text("\n".join(lin), encoding="utf-8")
print(len(lin), "segmentos ->", out)
