r"""Muestra las palabras de un clip con sus tiempos (ElevenLabs STT del qc.py de drama-ad-machine).
Uso (desde trabajo/videos/<Vxx>/):  python <repo>\herramientas\audio\palabras_toma.py TAKES\T02_v1.mp4 [otro.mp4 ...]
Imprime una linea por palabra (inicio-fin en s), la duracion del clip y los huecos (pausas) entre palabras mayores de 0,35 s.
La clave ELEVENLABS_API_KEY se lee del entorno o de la variable de usuario de Windows; nunca se imprime."""
import importlib.util
import os
import pathlib
import sys

repo = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("qc", repo / ".claude" / "skills" / "drama-ad-machine" / "scripts" / "qc.py")
qc = importlib.util.module_from_spec(spec)
sys.argv = [sys.argv[0]] + [a for a in sys.argv[1:]]
spec.loader.exec_module(qc)
key = os.environ.get("ELEVENLABS_API_KEY")
if not key:
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
        key = winreg.QueryValueEx(k, "ELEVENLABS_API_KEY")[0]
for v in sys.argv[1:]:
    res = qc.transcribe_elevenlabs(v, key)
    words = [w for w in (res.get("words") or []) if w.get("type", "word") == "word" and "end" in w]
    print(f"== {v}  (duracion {qc.clip_dur(v):.2f} s)")
    prev = 0.0
    for w in words:
        gap = w["start"] - prev
        print(f"  {w['start']:5.2f}-{w['end']:5.2f}  {w['text']}" + (f"   [pausa {gap:.2f} s antes]" if gap > 0.35 else ""))
        prev = w["end"]
