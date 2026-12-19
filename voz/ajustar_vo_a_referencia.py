"""Ajusta un VO de ElevenLabs Text to Dialogue (con tiempos) al ritmo de una referencia, frase a frase, SIN cambiar de tono:
recorta cada frase (sin la etiqueta de acting ni la pausa), la acelera con rubberband (pitch intacto) solo lo necesario y la recoloca
con los huecos de la referencia. Entrega el VO ajustado, el natural recortado (sin intro) y una tabla de tiempos.
Uso (raiz del repo creative):
  python herramientas/voz/ajustar_vo_a_referencia.py <X.tiempos.json> <X.mp3> <referencia_frases.json> <salida_dir> <prefijo> [--k=1.15] [--max=1.22] [--hueco-min=0.22]
referencia_frases.json = [{"t0": seg, "t1": seg}, ...] una por frase (la del audio original). La 1a entrada del dialogo es la linea de prueba y se descarta.
--k: cuanto mas largo se permite el espanol que el original (1.15 = 15 %). --max: tope de aceleracion por frase (>1.25 suena a prisa artificial).
Escribe <prefijo>_ajustado.wav/.mp3, <prefijo>_natural.mp3 (todas las frases pegadas sin intro, sin tocar) y <prefijo>_tiempos.json."""
import json, pathlib, subprocess, sys, tempfile
args = [a for a in sys.argv[1:] if not a.startswith("--")]
opt = {a.split("=")[0]: float(a.split("=")[1]) for a in sys.argv if a.startswith("--") and "=" in a}
K, MAXV, GMIN = opt.get("--k", 1.15), opt.get("--max", 1.22), opt.get("--hueco-min", 0.22)
tj, mp3, ref, out, pre = args[:5]
T = json.load(open(tj, encoding="utf8")); R = json.load(open(ref, encoding="utf8")); out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
al = T["alignment"]; ch, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
segs = T["voice_segments"][1:]
tmp = pathlib.Path(tempfile.mkdtemp()); frases = []
for i, s in enumerate(segs):
    a, b = s["character_start_index"], s["character_end_index"]
    txt = "".join(ch[a:b])
    if txt.lstrip().startswith("["): a += txt.index("]") + 1
    while ch[a] == " ": a += 1
    b -= 1
    while ch[b] in " ]pause[": b -= 1
    t0, t1 = max(st[a] - 0.25, s["start_time_seconds"], 0), min(en[b] + 0.12, s["end_time_seconds"] + 0.3)
    nat = t1 - t0; objetivo = (R[i]["t1"] - R[i]["t0"]) * K
    f = min(max(nat / objetivo, 1.0), MAXV)
    w = tmp / f"f{i:02d}.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t0:.3f}", "-t", f"{nat:.3f}", "-i", mp3, "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03", "-ac", "1", "-ar", "44100", str(w)], check=True)
    if f > 1.001:
        w2 = tmp / f"f{i:02d}_r.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(w), "-af", f"rubberband=tempo={f:.4f}:pitchq=quality", str(w2)], check=True); w = w2
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(w)]).strip())
    frases.append({"n": i + 1, "wav": str(w), "dur": dur, "nat": nat, "ref": R[i]["t1"] - R[i]["t0"], "aceleracion": round(f, 3), "t0_nat": t0})
# montaje con huecos de la referencia (minimo GMIN)
lista, t, tabla = [], 0.0, []
for i, fr in enumerate(frases):
    hueco = 0.0 if i == 0 else max((R[i]["t0"] - R[i - 1]["t1"]) * (1.0 if i else 0), GMIN)
    if hueco > 0:
        sil = tmp / f"s{i:02d}.wav"; subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", f"{hueco:.3f}", str(sil)], check=True); lista.append(sil); t += hueco
    tabla.append({"n": fr["n"], "inicio": round(t, 3), "fin": round(t + fr["dur"], 3), "dur": round(fr["dur"], 3), "dur_natural": round(fr["nat"], 3), "dur_original_en": round(fr["ref"], 3), "aceleracion": fr["aceleracion"]})
    lista.append(pathlib.Path(fr["wav"])); t += fr["dur"]
(tmp / "list.txt").write_text("".join(f"file '{p.as_posix()}'\n" for p in lista), encoding="utf8")
wav = out / f"{pre}_ajustado.wav"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"), "-ar", "44100", "-ac", "1", str(wav)], check=True)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-b:a", "192k", str(out / f"{pre}_ajustado.mp3")], check=True)
# natural: desde el inicio de la 1a frase hasta el final de la ultima, sin tocar
n0 = frases[0]["t0_nat"]; n1 = segs[-1]
subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{n0:.3f}", "-i", mp3, "-b:a", "192k", str(out / f"{pre}_natural.mp3")], check=True)
(out / f"{pre}_tiempos.json").write_text(json.dumps({"total_s": round(t, 2), "frases": tabla}, ensure_ascii=False, indent=1), encoding="utf8")
print("total ajustado", round(t, 1), "s")
for x in tabla: print(x["n"], x["inicio"], x["fin"], "ES", x["dur"], "nat", x["dur_natural"], "EN", x["dur_original_en"], "x", x["aceleracion"])
